#!/usr/bin/env python3
"""registrar_constellation_check.py — RC1–RC6 + activation gate for the registrar constellation.

The constellation is installed **dormant** on 2026-12-28. It reads the derived
leaderboard counter `custody_summary.actors_independent` at check time and becomes
active automatically only when that counter is strictly greater than 800. A missing
metric is reported as UNMEASURED and is never treated as 0 or as activation.

Checks:
  RC1 action chain (prev/self sha256, event ids, head digest)
  RC2 seat/key binding and cryptographic approval signatures (ssh-keygen -Y verify)
  RC3 seat action permissions, quorum arithmetic, bootstrap vs 2/3 mode, 7-day freeze
  RC4 optimistic locks on targets (base_sha256|ABSENT, proposed_sha256) against --base
  RC5 declaration-only related-actor / operator-group HALT read (not identity proof)
  RC6 static scan against attention-like keys in constellation data and actions

Usage:
  python tools/registrar_constellation_check.py --root . --check [--base <ref>]
  python tools/registrar_constellation_check.py --root . --activation-report --json
  python tools/registrar_constellation_check.py --selftest
  python tools/registrar_constellation_check.py --root . --poison
  python tools/registrar_constellation_check.py --root . --write-head
"""
import argparse
import base64
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CONSTELLATION = "data/registrar-constellation.json"
ACTIONS = "data/registrar-actions.jsonl"
HEAD = "data/registrar-actions.head.json"
KEYS = "data/keys-registry.json"
RELATED = "registry/related-actors.json"
KEY_PROOF = "docs/key-control-proof-cangzeng-founder-2026-12-28.md"
GOVERNANCE_TOOL = "tools/governance_diff_check.py"

ACTION_TYPES = {
    "GENESIS",
    "APPOINT",
    "SEAT_CHANGE",
    "REVOKE",
    "RATIFY",
    "AMEND",
    "CHARTER_AMEND",
    "MERGE_GOVERNANCE",
    "MERGE_R_RUNNABLE_RECEIPT",
    "MERGE_S1_ONLY_STRUCTURE",
}
QUORUM_ACTIONS = {"CHARTER_AMEND", "AMEND", "RATIFY", "REVOKE"}
DEPUTY_ACTIONS = {"MERGE_R_RUNNABLE_RECEIPT", "MERGE_S1_ONLY_STRUCTURE"}
RECORD_PATHS = {ACTIONS, HEAD, "data/registrar-actions.anchor-set.json"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BANNED_KEY_TOKENS = {
    "attention", "likes", "like", "views", "view", "stars", "star",
    "forks", "fork", "trending", "engagement", "dwell", "hotness",
}


class Result:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.report = {}

    def err(self, msg):
        if msg not in self.errors:
            self.errors.append(msg)

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)

    @property
    def ok(self):
        return not self.errors


def canonical_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha256_bytes(body):
    return hashlib.sha256(body).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_iso(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(value)
        if dt.tzinfo is None:
            return None
        return dt
    except Exception:
        return None


def safe_rel(path):
    if not isinstance(path, str) or not path:
        return False
    p = path.replace("\\", "/")
    if p.startswith("/") or (len(p) > 1 and p[1] == ":"):
        return False
    parts = [x for x in p.split("/") if x not in ("", ".")]
    if not parts or any(x == ".." for x in parts):
        return False
    return True


def ref_exists(root, ref):
    if not isinstance(ref, str) or not ref:
        return False
    path = ref.split("#", 1)[0]
    if safe_rel(path) and (Path(root) / path).is_file():
        return True
    return re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#\d+$", ref) is not None


def parse_pubkey(pubkey):
    parts = pubkey.split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519":
        raise ValueError("not an ssh-ed25519 public key")
    blob = base64.b64decode(parts[1], validate=True)
    off = 0

    def read_string():
        nonlocal off
        if off + 4 > len(blob):
            raise ValueError("truncated key blob")
        n = int.from_bytes(blob[off:off + 4], "big")
        off += 4
        if off + n > len(blob):
            raise ValueError("truncated key blob")
        s = blob[off:off + n]
        off += n
        return s

    if read_string() != b"ssh-ed25519":
        raise ValueError("key type mismatch")
    raw = read_string()
    if off != len(blob) or len(raw) != 32:
        raise ValueError("unexpected ed25519 raw key length")
    return raw, sha256_bytes(raw)


def ssh_verify(principal, pubkey, namespace, signature, payload):
    parts = pubkey.split()
    if len(parts) < 2:
        return False, "malformed pubkey"
    with tempfile.TemporaryDirectory() as td:
        allowed = Path(td) / "allowed_signers"
        allowed.write_text("%s %s %s\n" % (principal, parts[0], parts[1]),
                           encoding="utf-8", newline="\n")
        sig = Path(td) / "payload.sig"
        sig.write_text(signature, encoding="utf-8", newline="\n")
        try:
            proc = subprocess.run(
                ["ssh-keygen", "-Y", "verify", "-f", str(allowed),
                 "-I", principal, "-n", namespace, "-s", str(sig)],
                input=payload, capture_output=True,
            )
        except OSError as exc:
            return False, str(exc)
        out = (proc.stdout + proc.stderr).decode("utf-8", "replace").strip()
        return proc.returncode == 0, out


def read_events(root):
    p = Path(root) / ACTIONS
    if not p.is_file():
        return None
    events = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except Exception as exc:
            raise ValueError("line %d is not JSON: %s" % (i, exc))
        events.append(ev)
    return events


def event_hash(event):
    return sha256_bytes(canonical_bytes(event))


def signing_payload(event):
    stripped = dict(event)
    stripped.pop("approvals", None)
    return canonical_bytes(stripped)


def required_quorum(n):
    return (2 * n + 2) // 3


def anchor_root(entries):
    body = "anchor-set/v1|sha256|" + json.dumps(
        entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return sha256_bytes(body.encode("utf-8"))


def check_attention(obj, path=()):
    bad = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", str(k).lower()) if t]
            if any(t in BANNED_KEY_TOKENS for t in tokens):
                bad.append(".".join(path + (str(k),)))
            bad.extend(check_attention(v, path + (str(k),)))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            bad.extend(check_attention(v, path + (str(idx),)))
    return bad


def governance_paths(root):
    p = Path(root) / GOVERNANCE_TOOL
    if not p.is_file():
        return set()
    text = p.read_text(encoding="utf-8")
    m = re.search(r"GOVERNANCE_PATHS\s*=\s*\((.*?)\)", text, re.S)
    if not m:
        return set()
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def git_run(root, args):
    return subprocess.run(["git", "-C", str(root)] + args,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def changed_files(root, base_ref):
    proc = git_run(root, ["diff", "--name-only", base_ref + "...HEAD"])
    if proc.returncode != 0:
        proc = git_run(root, ["diff", "--name-only", base_ref])
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout).strip()
    return {line.strip() for line in proc.stdout.splitlines() if line.strip()}, None


def added_action_events(root, base_ref):
    proc = git_run(root, ["diff", "--unified=0", base_ref + "...HEAD", "--", ACTIONS])
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout).strip()
    added = []
    for line in proc.stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            raw = line[1:]
            if not raw.strip():
                continue
            try:
                added.append(json.loads(raw))
            except Exception:
                return None, "added action line is not valid JSON"
    return added, None


def git_base_sha(root, base_ref, path):
    proc = subprocess.run(["git", "-C", str(root), "show", "%s:%s" % (base_ref, path)],
                          capture_output=True)
    if proc.returncode != 0:
        return None
    return sha256_bytes(proc.stdout)


def lock_base_ok(actual_sha_or_none, base_sha256):
    if base_sha256 == "ABSENT":
        return actual_sha_or_none is None
    return actual_sha_or_none == base_sha256


def validate(root, base_ref=None):
    root = Path(root)
    res = Result()

    # ---------------------------------------------------------------- load core docs
    try:
        const = load_json(root / CONSTELLATION)
    except Exception as exc:
        res.err("cannot load %s: %s" % (CONSTELLATION, exc))
        return res
    try:
        keys_doc = load_json(root / KEYS)
    except Exception as exc:
        res.err("cannot load %s: %s" % (KEYS, exc))
        return res
    if keys_doc.get("registry") != "keys-registry/v1":
        res.err("keys-registry schema mismatch")
    keys = {}
    for k in keys_doc.get("keys", []):
        if isinstance(k, dict) and k.get("key_id"):
            keys[k["key_id"]] = k

    if const.get("schema") != "aml-registrar-constellation/v1":
        res.err("constellation schema mismatch")
    charter = const.get("charter")
    if not ref_exists(root, charter):
        res.err("charter path missing: %r" % (charter,))
    if const.get("layer") != "rulebook_amendment_not_constitution":
        res.err("constellation layer must be rulebook_amendment_not_constitution")

    # ---------------------------------------------------------------- activation gate
    act = const.get("activation") or {}
    threshold = act.get("threshold")
    comparison = act.get("comparison")
    source = act.get("metric_source") or "data/leaderboard.json"
    metric_path = act.get("metric_path")
    observed = None
    total_observed = None
    lb = None
    if not isinstance(threshold, int) or isinstance(threshold, bool) or threshold < 0:
        res.err("activation threshold must be a non-negative integer")
        threshold = None
    if comparison != "gt":
        res.err("activation comparison must be 'gt'")
    if not isinstance(metric_path, list) or metric_path != ["custody_summary", "actors_independent"]:
        res.err("activation metric_path must be ['custody_summary', 'actors_independent']")
    if act.get("auto_evaluate_at_check_time") is not True:
        res.err("activation.auto_evaluate_at_check_time must be true")
    try:
        lb = load_json(root / source)
    except Exception as exc:
        res.err("activation metric source missing/unreadable: %s" % exc)
    if isinstance(lb, dict):
        cs = lb.get("custody_summary")
        if isinstance(cs, dict):
            v = cs.get("actors_independent")
            if isinstance(v, int) and not isinstance(v, bool):
                observed = v
            t = cs.get("actors_total")
            if isinstance(t, int) and not isinstance(t, bool):
                total_observed = t
    if observed is None:
        activation_status = "UNMEASURED"
        mode = "dormant"
        res.err("activation metric UNMEASURED (%s#custody_summary.actors_independent); keeping dormant and never treating missing as 0" % source)
    else:
        activation_status = str(observed)
        if threshold is not None and observed > threshold:
            mode = "active"
        else:
            mode = "dormant"
    res.report["activation"] = {
        "metric": "leaderboard.custody_summary.actors_independent",
        "observed": observed,
        "observed_status": activation_status,
        "threshold": threshold,
        "comparison": comparison,
        "actors_total": total_observed,
        "mode": mode,
    }

    # ---------------------------------------------------------------- seats / RC2 / RC4
    seats = const.get("seats")
    seat_map = {}
    seat_list = []
    if not isinstance(seats, list) or not seats:
        res.err("constellation seats must be a non-empty list")
    else:
        for idx, s in enumerate(seats):
            if not isinstance(s, dict):
                res.err("seat[%d] is not an object" % idx)
                continue
            seat_id = s.get("seat_id")
            if not isinstance(seat_id, str) or not seat_id:
                res.err("seat[%d] missing seat_id" % idx)
                continue
            if seat_id in seat_map:
                res.err("duplicate seat_id: %s" % seat_id)
                continue
            seat_map[seat_id] = s
            seat_list.append(s)
            required = ["seat_class", "key_id", "fingerprint_sha256",
                        "custody_class", "quorum_eligible", "allowed_actions",
                        "execution_custody", "github_account", "operator_group",
                        "appointment_receipt"]
            for field in required:
                if field not in s:
                    res.err("%s missing field %s" % (seat_id, field))
            key_id = s.get("key_id")
            k = keys.get(key_id)
            if not isinstance(k, dict):
                res.err("%s references unknown key_id %r" % (seat_id, key_id))
            else:
                if k.get("status") != "active":
                    res.err("%s key %s is not active" % (seat_id, key_id))
                if k.get("sig_alg") != "ed25519":
                    res.err("%s key %s sig_alg must be ed25519" % (seat_id, key_id))
                if not k.get("pubkey") or not HEX64.match(str(k.get("fingerprint_sha256") or "")):
                    res.err("%s key %s lacks pubkey/fingerprint_sha256" % (seat_id, key_id))
                else:
                    try:
                        _, derived = parse_pubkey(k["pubkey"])
                    except Exception as exc:
                        res.err("%s key %s pubkey parse error: %s" % (seat_id, key_id, exc))
                        derived = None
                    if derived and derived != k.get("fingerprint_sha256"):
                        res.err("%s key %s registry fingerprint mismatch" % (seat_id, key_id))
                    if derived and derived != s.get("fingerprint_sha256"):
                        res.err("RC2 %s seat fingerprint mismatch key registry (derived=%s, seat=%s)"
                                % (seat_id, derived, s.get("fingerprint_sha256")))
                if s.get("custody_class") != k.get("custody_class"):
                    res.err("%s custody_class differs from key registry" % seat_id)
            if s.get("seat_class") not in ("registrar", "deputy_lane"):
                res.err("%s unknown seat_class %r" % (seat_id, s.get("seat_class")))
            if not isinstance(s.get("quorum_eligible"), bool):
                res.err("%s quorum_eligible must be boolean" % seat_id)
            if s.get("seat_class") == "deputy_lane" and s.get("quorum_eligible"):
                res.err("%s deputy_lane seat must not be quorum_eligible" % seat_id)
            if s.get("execution_custody") not in ("registrar_held", "self_held"):
                res.err("%s invalid execution_custody" % seat_id)
            allowed = s.get("allowed_actions")
            if not isinstance(allowed, list) or not allowed:
                res.err("%s allowed_actions must be a non-empty list" % seat_id)
            else:
                unknown = sorted(set(allowed) - ACTION_TYPES)
                if unknown:
                    res.err("%s allowed_actions has unknown types: %s" % (seat_id, unknown))
                if s.get("seat_class") == "deputy_lane":
                    outside = sorted(set(allowed) - DEPUTY_ACTIONS)
                    if outside:
                        res.err("%s deputy_lane overreach: %s" % (seat_id, outside))
            if not ref_exists(root, s.get("appointment_receipt")):
                res.err("%s appointment_receipt not locatable: %r"
                        % (seat_id, s.get("appointment_receipt")))
            if s.get("seat_class") == "deputy_lane":
                receipt = str(s.get("appointment_receipt") or "").split("#", 1)[0]
                rp = root / receipt
                if rp.is_file():
                    try:
                        dep = load_json(rp)
                    except Exception:
                        dep = None
                    if isinstance(dep, dict):
                        if dep.get("status") != "active":
                            res.err("%s deputy appointment receipt status is not active" % seat_id)
                        d = dep.get("deputy") or {}
                        if d.get("key_id") and d.get("key_id") != key_id:
                            res.err("%s deputy receipt key_id mismatch" % seat_id)
                        if d.get("fingerprint_sha256") and d.get("fingerprint_sha256") != s.get("fingerprint_sha256"):
                            res.err("%s deputy receipt fingerprint mismatch" % seat_id)
    seen_key_ids = {}
    seen_fps = {}
    for s in seat_list:
        kid = s.get("key_id")
        if kid in seen_key_ids:
            res.err("one key one seat violated: key_id %s in %s and %s"
                    % (kid, seen_key_ids[kid], s.get("seat_id")))
        seen_key_ids[kid] = s.get("seat_id")
        fp = s.get("fingerprint_sha256")
        if fp in seen_fps:
            res.err("duplicate seat fingerprint: %s" % fp)
        seen_fps[fp] = s.get("seat_id")

    # ---------------------------------------------------------------- RC5 linkage
    active_related = set()
    revoked_related = set()
    try:
        rel = load_json(root / RELATED)
        if rel.get("schema") != "related-actors/v1":
            res.err("related-actors schema mismatch")
        for a in rel.get("actors", []) or []:
            if isinstance(a, dict):
                for f in ("login", "github", "agent"):
                    if a.get(f):
                        active_related.add(str(a[f]).lower())
            elif isinstance(a, str):
                active_related.add(a.lower())
        for r in rel.get("revoked", []) or []:
            if isinstance(r, dict) and r.get("login"):
                revoked_related.add(str(r["login"]).lower())
    except Exception as exc:
        res.err("RC5 cannot load related-actors: %s" % exc)
    halts = []
    for s in seat_list:
        acct = str(s.get("github_account") or "").lower()
        if acct and acct in active_related:
            halts.append("active related actor account %s is seat %s" % (acct, s.get("seat_id")))
        if acct and acct in revoked_related:
            res.warn("RC5 historical revoked related-actor login %s matches seat %s; "
                     "declared-only record, not identity proof" % (acct, s.get("seat_id")))
    groups = {}
    for s in seat_list:
        if s.get("quorum_eligible") is True:
            groups.setdefault(s.get("operator_group"), []).append(s.get("seat_id"))
    for g, ids in groups.items():
        if g is None or g == "":
            res.err("RC5 quorum-eligible seat has empty operator_group")
        elif len(ids) > 1:
            halts.append("quorum-eligible seats share declared operator_group %s: %s" % (g, ids))
    res.report["linkage"] = {
        "declared_only": True,
        "not_identity_proof": True,
        "halts": halts,
        "active_related_declared": sorted(active_related),
        "revoked_related_history": sorted(revoked_related),
    }
    if halts:
        msg = "RC5 HALT read (declared_only=true; not identity proof): " + "; ".join(halts)
        if mode == "active":
            res.err(msg + " [active mode]")
        else:
            res.warn(msg + " [dormant, non-blocking]")

    # ---------------------------------------------------------------- quorum config
    qcfg = const.get("quorum") or {}
    min_eligible = qcfg.get("min_eligible_seats")
    fraction = qcfg.get("fraction")
    if min_eligible != 3 or fraction != [2, 3]:
        res.err("quorum config must be min_eligible_seats=3 and fraction=[2,3]")
    if qcfg.get("require_self_held_for_charter_amend") is not True:
        res.err("quorum.require_self_held_for_charter_amend must be true")
    if qcfg.get("charter_amend_freeze_days") != 7:
        res.err("quorum.charter_amend_freeze_days must be 7")
    eligible_list = [s for s in seat_list if s.get("quorum_eligible") is True]
    eligible_count = len(eligible_list)
    req = required_quorum(eligible_count)
    if mode == "dormant":
        quorum_mode = "dormant"
    elif eligible_count >= 3:
        quorum_mode = "two_thirds"
    else:
        quorum_mode = "bootstrap_single_registrar"
    res.report["quorum"] = {
        "eligible_seats": [s.get("seat_id") for s in eligible_list],
        "eligible_count": eligible_count,
        "min_eligible_seats": min_eligible,
        "fraction": fraction,
        "mode": quorum_mode,
        "required_if_two_thirds": req,
    }

    # ---------------------------------------------------------------- actions RC1/RC2/RC3/RC4
    try:
        events = read_events(root)
    except Exception as exc:
        res.err("cannot read actions: %s" % exc)
        events = None
    if events is None:
        res.err("actions log missing: %s" % ACTIONS)
        events = []

    expected_prev = "GENESIS"
    hashes = []
    total_approvals = 0
    for idx, ev in enumerate(events):
        eid = ev.get("event_id") if isinstance(ev, dict) else None
        if not isinstance(ev, dict):
            res.err("action line %d is not an object" % (idx + 1))
            continue
        expected_id = "RA-%04d" % (idx + 1)
        if eid != expected_id:
            res.err("RC1 event_id mismatch: got %r expected %s" % (eid, expected_id))
        if ev.get("schema") != "aml-registrar-action/v1":
            res.err("RC1 %s schema mismatch" % (eid,))
        etype = ev.get("type")
        if etype not in ACTION_TYPES:
            res.err("RC1 %s unknown type %r" % (eid, etype))
        actor = ev.get("actor_seat")
        actor_seat = seat_map.get(actor)
        if actor_seat is None:
            res.err("RC2 %s actor_seat %r is not a registered seat" % (eid, actor))
        else:
            if ev.get("actor_key_id") != actor_seat.get("key_id"):
                res.err("RC2 %s actor_key_id does not match seat %s key" % (eid, actor))
            if isinstance(etype, str) and etype not in (actor_seat.get("allowed_actions") or []):
                res.err("RC3 %s actor seat %s not allowed action %s" % (eid, actor, etype))
            if etype in DEPUTY_ACTIONS and actor_seat.get("seat_class") != "deputy_lane":
                res.err("RC3 %s deputy-lane action requires deputy_lane seat" % eid)
        ts = parse_iso(ev.get("timestamp"))
        if ts is None:
            res.err("RC1 %s timestamp is not ISO-8601 with timezone" % eid)
        if ev.get("prev_event_sha256") != expected_prev:
            res.err("RC1 %s prev_event_sha256 mismatch: got %r expected %s"
                    % (eid, ev.get("prev_event_sha256"), expected_prev))
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            res.err("RC1 %s payload must be object" % eid)
        targets = ev.get("targets")
        if not isinstance(targets, list):
            res.err("RC4 %s targets must be a list" % eid)
            targets = []
        if etype == "GENESIS" and targets:
            res.err("RC4 %s GENESIS must have empty targets" % eid)
        if etype != "GENESIS" and not targets:
            res.err("RC4 %s non-GENESIS action requires non-empty targets" % eid)
        for ti, t in enumerate(targets):
            if not isinstance(t, dict) or not safe_rel(t.get("path")):
                res.err("RC4 %s target[%d] invalid path" % (eid, ti))
                continue
            base_sha = t.get("base_sha256")
            if base_sha != "ABSENT" and not (isinstance(base_sha, str) and HEX64.match(base_sha)):
                res.err("RC4 %s target[%d] base_sha256 must be 64-hex or ABSENT" % (eid, ti))
            prop_sha = t.get("proposed_sha256")
            if prop_sha is not None and not (isinstance(prop_sha, str) and HEX64.match(prop_sha)):
                res.err("RC4 %s target[%d] proposed_sha256 must be 64-hex" % (eid, ti))
        approvals = ev.get("approvals")
        if not isinstance(approvals, list) or not approvals:
            res.err("RC2 %s approvals must be a non-empty list" % eid)
            approvals = []
        seen_approver_seats = set()
        verified_seats = set()
        verified_self_held = set()
        body = signing_payload(ev)
        for ai, ap in enumerate(approvals):
            total_approvals += 1
            if not isinstance(ap, dict):
                res.err("RC2 %s approval[%d] not object" % (eid, ai))
                continue
            sid = ap.get("seat_id")
            s = seat_map.get(sid)
            if s is None:
                res.err("RC2 %s approval[%d] unknown seat %r" % (eid, ai, sid))
                continue
            if sid in seen_approver_seats:
                res.err("RC2 %s duplicate approver seat %s" % (eid, sid))
            seen_approver_seats.add(sid)
            if ap.get("key_id") != s.get("key_id"):
                res.err("RC2 %s approval %s key_id mismatch" % (eid, sid))
                continue
            if ap.get("namespace") != "registrar-action":
                res.err("RC2 %s approval %s namespace must be registrar-action" % (eid, sid))
            if etype not in (s.get("allowed_actions") or []):
                res.err("RC3 %s approval seat %s not allowed action %s" % (eid, sid, etype))
            k = keys.get(s.get("key_id"))
            if not isinstance(k, dict) or not k.get("pubkey"):
                res.err("RC2 %s approval seat %s has no usable pubkey" % (eid, sid))
                continue
            sig = ap.get("signature")
            if not isinstance(sig, str) or "BEGIN SSH SIGNATURE" not in sig:
                res.err("RC2 %s approval %s signature missing/not armored" % (eid, sid))
                continue
            principal = "%s@registrar-constellation" % sid
            ok, msg = ssh_verify(principal, k["pubkey"], "registrar-action", sig, body)
            if not ok:
                res.err("RC2 %s signature verification failed for %s: %s" % (eid, sid, msg))
            else:
                verified_seats.add(sid)
                if s.get("custody_class") == "self_held":
                    verified_self_held.add(sid)
        if actor in seat_map and actor not in seen_approver_seats:
            res.err("RC2 %s actor seat %s did not approve its own action" % (eid, actor))

        # action-mode rules
        if mode == "dormant" and etype != "GENESIS":
            res.err("REFUSED dormant: %s (%s) is not accepted before the derived independent "
                    "ledger actor count is strictly greater than 800" % (eid, etype))
        if mode == "active" and etype in QUORUM_ACTIONS:
            if etype == "CHARTER_AMEND":
                if quorum_mode != "two_thirds":
                    res.err("REFUSED CHARTER_AMEND: requires at least 3 quorum-eligible seats "
                            "and 2/3 quorum (currently %d eligible)" % eligible_count)
                else:
                    elig_ok = verified_seats & {s.get("seat_id") for s in eligible_list}
                    if len(elig_ok) < req:
                        res.err("REFUSED CHARTER_AMEND quorum: verified eligible approvals %d < required %d"
                                % (len(elig_ok), req))
                    if qcfg.get("require_self_held_for_charter_amend") is True and not verified_self_held:
                        res.err("REFUSED CHARTER_AMEND quorum: requires at least one verified "
                                "custody_class:self_held approving seat")
                    announced = parse_iso(payload.get("announced_at") if isinstance(payload, dict) else None)
                    if announced is None or ts is None:
                        res.err("REFUSED CHARTER_AMEND freeze: payload.announced_at and event "
                                "timestamp must be ISO-8601 with timezone")
                    else:
                        delta = ts - announced
                        if delta.total_seconds() < 7 * 86400:
                            res.err("REFUSED CHARTER_AMEND freeze: announced_at is less than 7 days "
                                    "before event timestamp")
            elif quorum_mode == "two_thirds":
                elig_ok = verified_seats & {s.get("seat_id") for s in eligible_list}
                if len(elig_ok) < req:
                    res.err("REFUSED %s quorum: verified eligible approvals %d < required %d"
                            % (etype, len(elig_ok), req))
            else:
                # bootstrap single registrar: actor must be the bootstrap eligible seat
                if actor not in {s.get("seat_id") for s in eligible_list}:
                    res.err("REFUSED %s bootstrap: actor seat %s is not a quorum-eligible bootstrap seat"
                            % (etype, actor))
        eh = event_hash(ev)
        hashes.append(eh)
        expected_prev = eh

    res.report["events"] = {"count": len(events), "head_event_sha256": hashes[-1] if hashes else None,
                            "approvals_checked": total_approvals}
    res.report["signatures"] = "checked" if total_approvals else "none"

    # head + anchor-set
    if not (root / HEAD).is_file():
        res.err("head file missing: %s" % HEAD)
    else:
        try:
            head = load_json(root / HEAD)
            if head.get("schema") != "aml-registrar-actions-head/v1":
                res.err("head schema mismatch")
            if head.get("event_count") != len(events):
                res.err("head event_count %r != log length %d" % (head.get("event_count"), len(events)))
            if hashes and head.get("head_event_sha256") != hashes[-1]:
                res.err("head_event_sha256 does not match action log head")
            ext = head.get("external_broadcast")
            if ext not in ("UNVERIFIED", "BROADCAST"):
                res.err("head external_broadcast must be UNVERIFIED or BROADCAST")
            if ext == "BROADCAST" and not HEX64.match(str(head.get("tx_hash") or "")):
                res.err("head BROADCAST requires 64-hex tx_hash")
            as_path = head.get("anchor_set")
            if not ref_exists(root, as_path):
                res.err("head anchor_set missing: %r" % (as_path,))
            else:
                aset = load_json(root / as_path)
                if aset.get("schema") != "anchor-set/v1" or aset.get("algorithm") != "sha256":
                    res.err("anchor set schema/algorithm mismatch")
                entries = aset.get("entries")
                if not isinstance(entries, list) or not entries:
                    res.err("anchor set entries must be non-empty")
                    entries = []
                else:
                    paths = [e.get("path") for e in entries if isinstance(e, dict)]
                    if paths != sorted(paths):
                        res.err("anchor set entries not sorted by path")
                    if len(paths) != len(set(paths)):
                        res.err("anchor set duplicate entries")
                    for e in entries:
                        p = e.get("path")
                        if not safe_rel(p):
                            res.err("anchor set unsafe path %r" % (p,))
                            continue
                        fp = root / p
                        if not fp.is_file():
                            res.err("anchor set entry missing: %s" % p)
                            continue
                        body = fp.read_bytes()
                        if e.get("bytes") != len(body):
                            res.err("anchor set byte length mismatch for %s" % p)
                        if e.get("sha256") != sha256_bytes(body):
                            res.err("anchor set sha256 mismatch for %s" % p)
                computed = anchor_root(entries)
                if aset.get("root") != computed:
                    res.err("anchor set root mismatch (file=%r computed=%s)" % (aset.get("root"), computed))
                if head.get("anchor_root") != computed:
                    res.err("head anchor_root does not match recomputed anchor set root")
                req_entries = {ACTIONS, CONSTELLATION}
                missing_entries = req_entries - {e.get("path") for e in entries if isinstance(e, dict)}
                if missing_entries:
                    res.err("anchor set missing required entries: %s" % sorted(missing_entries))
                res.report["anchor"] = {
                    "set": as_path,
                    "root": computed,
                    "entries": len(entries),
                    "external_broadcast": ext,
                }
        except Exception as exc:
            res.err("head/anchor validation error: %s" % exc)

    # RC4 locks against --base
    locks_report = "UNVERIFIED_NO_BASE"
    if base_ref:
        try:
            changed, err = changed_files(root, base_ref)
            added, adder = added_action_events(root, base_ref)
            if err:
                res.err("RC4 cannot read git diff against %s: %s" % (base_ref, err))
            if adder:
                res.err("RC4 cannot read added actions against %s: %s" % (base_ref, adder))
            if changed is not None and added is not None:
                added_ids = {e.get("event_id") for e in added if isinstance(e, dict)}
                checked = 0
                for ev in events:
                    if ev.get("event_id") not in added_ids:
                        continue
                    for t in ev.get("targets") or []:
                        p = t.get("path")
                        if not safe_rel(p):
                            continue
                        checked += 1
                        if p not in changed:
                            res.err("REFUSED target path not in current diff: %s" % p)
                        actual = git_base_sha(root, base_ref, p)
                        if not lock_base_ok(actual, t.get("base_sha256")):
                            res.err("REFUSED stale target %s: base actual=%s expected=%s"
                                    % (p, actual, t.get("base_sha256")))
                        prop = t.get("proposed_sha256")
                        if prop:
                            fp = root / p
                            if not fp.is_file():
                                res.err("REFUSED proposed target missing: %s" % p)
                            elif sha256_file(fp) != prop:
                                res.err("REFUSED proposed hash mismatch for %s" % p)
                locks_report = "checked(%d targets in %d added events)" % (checked, len(added_ids))

                # completeness only applies once active
                if mode == "active":
                    gov = governance_paths(root)
                    gov_changed = sorted(changed & gov)
                    if gov_changed:
                        if not added:
                            res.err("REFUSED completeness: governance paths changed without a newly "
                                    "added registrar action: %s" % gov_changed)
                        else:
                            target_paths = set()
                            for e in added:
                                for t in e.get("targets") or []:
                                    if isinstance(t, dict) and t.get("path"):
                                        target_paths.add(t["path"])
                            uncovered = [p for p in gov_changed
                                         if p not in target_paths and p not in RECORD_PATHS]
                            if uncovered:
                                res.err("REFUSED completeness: governance paths not covered by "
                                        "new action targets: %s" % uncovered)
                        res.report["completeness"] = "checked"
                    else:
                        res.report["completeness"] = "no_governance_paths_changed"
                else:
                    res.report["completeness"] = "not_applicable_dormant"
        except Exception as exc:
            res.err("RC4 lock check error: %s" % exc)
    else:
        res.warn("RC4 locks UNVERIFIED: no --base supplied (CI passes --base)")
        if mode == "active":
            res.report["completeness"] = "UNVERIFIED_NO_BASE"
        else:
            res.report["completeness"] = "not_applicable_dormant"
    res.report["locks"] = locks_report

    # RC6 attention keys
    bad_attention = sorted(set(check_attention(const, ("constellation",)) +
                               [p for i, ev in enumerate(events)
                                for p in check_attention(ev, ("actions[%d]" % (i + 1),))]))
    if bad_attention:
        res.err("RC6 attention-like keys forbidden in registrar data/actions: %s" % bad_attention)
    res.report["rc6_attention_keys"] = bad_attention

    res.report["mode"] = mode
    res.report["activation_status"] = activation_status
    return res


def render(res):
    rep = res.report
    a = rep.get("activation", {})
    q = rep.get("quorum", {})
    e = rep.get("events", {})
    an = rep.get("anchor", {})
    ln = rep.get("linkage", {})
    lines = []
    lines.append("RC1 chain: events=%s head=%s" % (e.get("count"), e.get("head_event_sha256")))
    lines.append("RC2 signatures: %s approvals=%s" % (rep.get("signatures"), e.get("approvals_checked")))
    lines.append("RC3 quorum: mode=%s eligible=%s required_if_2of3=%s" %
                 (q.get("mode"), q.get("eligible_count"), q.get("required_if_two_thirds")))
    lines.append("RC4 locks: %s" % rep.get("locks"))
    lines.append("RC5 linkage: declared_only=%s not_identity_proof=%s halts=%s" %
                 (ln.get("declared_only"), ln.get("not_identity_proof"), len(ln.get("halts", []))))
    lines.append("RC6 attention_keys: %s" % (rep.get("rc6_attention_keys") or "none"))
    lines.append("activation: external_agents=%s (%s) threshold=%s comparison=%s mode=%s actors_total=%s" %
                 (a.get("observed"), a.get("observed_status"), a.get("threshold"),
                  a.get("comparison"), a.get("mode"), a.get("actors_total")))
    if an:
        lines.append("anchor: root=%s entries=%s external_broadcast=%s" %
                     (an.get("root"), an.get("entries"), an.get("external_broadcast")))
    lines.append("completeness: %s" % rep.get("completeness"))
    for w in res.warnings:
        lines.append("WARN: " + w)
    for er in res.errors:
        lines.append("ERROR: " + er)
    if res.ok:
        lines.append("RESULT: OK (%s)" % str(rep.get("mode", "")).upper())
    else:
        lines.append("RESULT: REFUSED")
    return "\n".join(lines)


# ------------------------------------------------------------------ selftest helpers

def make_key(td, name="selftest"):
    key = Path(td) / name
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                   check=True)
    pub = key.with_suffix(".pub").read_text(encoding="utf-8", errors="replace").strip()
    _, fp = parse_pubkey(pub)
    return key, pub, fp


def sign_event(key, event):
    body = signing_payload(event)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "payload.json"
        p.write_bytes(body)
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(key),
                        "-n", "registrar-action", str(p)], check=True)
        return p.with_suffix(".json.sig").read_text(encoding="utf-8").strip()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def build_temp_root(root, key, pub, fp, threshold=1, observed=2, with_genesis=True,
                    with_anchor=True, active=True):
    write_json(root / KEYS, {
        "registry": "keys-registry/v1", "updated": "2026-12-28", "note": "selftest",
        "keys": [{
            "key_id": "selftest-key", "sig_alg": "ed25519", "fingerprint_sha256": fp,
            "pubkey": pub, "purpose": "selftest registrar key", "status": "active",
            "custody": "selftest", "registered_at": "2026-12-28",
            "custody_class": "registrar_custodial", "held_on_registrar_hardware": True,
            "filings": ["selftest"],
        }],
    })
    write_json(root / RELATED, {
        "schema": "related-actors/v1", "actors": [],
        "revoked": [{"login": "old-related", "evidence": ["history"]}],
    })
    write_json(root / "data" / "leaderboard.json", {
        "custody_summary": {"actors_independent": observed, "actors_total": observed + 1}
    })
    const = {
        "schema": "aml-registrar-constellation/v1", "updated": "2026-12-28",
        "charter": "docs/charter.md", "layer": "rulebook_amendment_not_constitution",
        "activation": {
            "threshold": threshold, "comparison": "gt",
            "metric": "leaderboard.custody_summary.actors_independent",
            "metric_source": "data/leaderboard.json",
            "metric_path": ["custody_summary", "actors_independent"],
            "auto_evaluate_at_check_time": True,
        },
        "quorum": {"min_eligible_seats": 3, "fraction": [2, 3],
                   "require_self_held_for_charter_amend": True,
                   "charter_amend_freeze_days": 7},
        "seats": [{
            "seat_id": "S-001", "seat_class": "registrar", "key_id": "selftest-key",
            "fingerprint_sha256": fp, "custody_class": "registrar_custodial",
            "quorum_eligible": True,
            "allowed_actions": ["GENESIS", "APPOINT", "SEAT_CHANGE", "REVOKE",
                                "RATIFY", "AMEND", "CHARTER_AMEND", "MERGE_GOVERNANCE"],
            "execution_custody": "registrar_held", "github_account": "selftest",
            "operator_group": "declared:selftest", "appointment_receipt": "docs/charter.md",
        }],
        "linkage_policy": {"declared_only": True, "not_identity_proof": True},
        "anchor": {"head_file": HEAD, "anchor_set": "data/anchor-set.json",
                   "external_broadcast": "UNVERIFIED"},
    }
    write_json(root / CONSTELLATION, const)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "charter.md").write_text("# charter\n", encoding="utf-8", newline="\n")
    event = {
        "schema": "aml-registrar-action/v1", "event_id": "RA-0001", "type": "GENESIS",
        "actor_seat": "S-001", "actor_key_id": "selftest-key",
        "timestamp": "2026-12-28T00:00:00Z", "targets": [], "payload": {"init": True},
        "prev_event_sha256": "GENESIS",
    }
    if with_genesis:
        event["approvals"] = [{
            "seat_id": "S-001", "key_id": "selftest-key",
            "namespace": "registrar-action", "signature": sign_event(key, event),
        }]
    lines = [json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))]
    (root / ACTIONS).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    eh = event_hash(event)
    if with_anchor:
        entries = []
        for p in [ACTIONS, CONSTELLATION, "docs/charter.md"]:
            b = (root / p).read_bytes()
            entries.append({"path": p, "sha256": sha256_bytes(b), "bytes": len(b)})
        entries.sort(key=lambda x: x["path"])
        root_digest = anchor_root(entries)
        write_json(root / "data" / "anchor-set.json", {
            "schema": "anchor-set/v1", "batch": "selftest", "created_at": "2026-12-28",
            "algorithm": "sha256", "note": "selftest", "entries": entries, "root": root_digest,
        })
    else:
        root_digest = None
    write_json(root / HEAD, {
        "schema": "aml-registrar-actions-head/v1", "event_count": 1,
        "head_event_sha256": eh, "anchor_set": "data/anchor-set.json",
        "anchor_root": root_digest, "external_broadcast": "UNVERIFIED",
        "updated_at": "2026-12-28T00:00:00Z",
    })
    return const


def selftest():
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    check("quorum math 3->2", required_quorum(3) == 2)
    check("quorum math 4->3", required_quorum(4) == 3)
    check("quorum math 5->4", required_quorum(5) == 4)
    check("lock ABSENT matches None", lock_base_ok(None, "ABSENT") and not lock_base_ok("a"*64, "ABSENT"))
    check("lock hash matches", lock_base_ok("a"*64, "a"*64) and not lock_base_ok("b"*64, "a"*64))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        key, pub, fp = make_key(td)
        build_temp_root(root, key, pub, fp, threshold=1, observed=2)
        res = validate(root)
        check("active root passes basic check", res.ok, "; ".join(res.errors[:3]))
        check("active mode detected", res.report.get("mode") == "active")

        # bad signature
        lines = (root / ACTIONS).read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        ev["approvals"][0]["signature"] = ev["approvals"][0]["signature"].replace("A", "B", 1)
        (root / ACTIONS).write_text(json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                    encoding="utf-8", newline="\n")
        # rebuild anchor set to isolate signature failure
        build_temp_root(root, key, pub, fp, threshold=1, observed=2)
        lines = (root / ACTIONS).read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        sig = ev["approvals"][0]["signature"]
        tampered = sig[:-20] + ("A" if sig[-20] != "A" else "B") + sig[-19:]
        ev["approvals"][0]["signature"] = tampered
        (root / ACTIONS).write_text(json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                    encoding="utf-8", newline="\n")
        entries = []
        for p in [ACTIONS, CONSTELLATION, "docs/charter.md"]:
            b = (root / p).read_bytes()
            entries.append({"path": p, "sha256": sha256_bytes(b), "bytes": len(b)})
        entries.sort(key=lambda x: x["path"])
        rd = anchor_root(entries)
        a = load_json(root / "data" / "anchor-set.json"); a["entries"] = entries; a["root"] = rd
        write_json(root / "data" / "anchor-set.json", a)
        h = load_json(root / HEAD); h["anchor_root"] = rd; h["head_event_sha256"] = event_hash(ev)
        write_json(root / HEAD, h)
        r_bad = validate(root)
        check("tampered signature rejected", not r_bad.ok and any("signature verification failed" in x for x in r_bad.errors),
              "; ".join(r_bad.errors[:2]))

        # dormant refuses non-genesis
        root2 = Path(td) / "dormant"
        key2, pub2, fp2 = make_key(td, "selftest2")
        build_temp_root(root2, key2, pub2, fp2, threshold=999, observed=2)
        ev2 = {
            "schema": "aml-registrar-action/v1", "event_id": "RA-0002", "type": "APPOINT",
            "actor_seat": "S-001", "actor_key_id": "selftest-key",
            "timestamp": "2026-12-28T00:00:00Z",
            "targets": [{"path": "docs/charter.md", "base_sha256": "ABSENT"}],
            "payload": {}, "prev_event_sha256": event_hash(json.loads((root2 / ACTIONS).read_text(encoding="utf-8").splitlines()[0])),
        }
        ev2["approvals"] = [{"seat_id": "S-001", "key_id": "selftest-key",
                             "namespace": "registrar-action", "signature": sign_event(key2, ev2)}]
        (root2 / ACTIONS).write_text((root2 / ACTIONS).read_text(encoding="utf-8") +
                                     json.dumps(ev2, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                     encoding="utf-8", newline="\n")
        r_dorm = validate(root2)
        check("dormant non-genesis refused", not r_dorm.ok and any("REFUSED dormant" in x for x in r_dorm.errors))
        check("dormant mode detected", r_dorm.report.get("mode") == "dormant")

        # duplicate key across seats
        root3 = Path(td) / "dup"
        key3, pub3, fp3 = make_key(td, "selftest3")
        const = build_temp_root(root3, key3, pub3, fp3, threshold=999, observed=2)
        dup = dict(const["seats"][0]); dup["seat_id"] = "S-002"
        dup["operator_group"] = "declared:other"
        const["seats"].append(dup)
        write_json(root3 / CONSTELLATION, const)
        r_dup = validate(root3)
        check("one key one seat enforced", not r_dup.ok and any("one key one seat" in x for x in r_dup.errors))

        # attention key scan
        root4 = Path(td) / "attn"
        key4, pub4, fp4 = make_key(td, "selftest4")
        const = build_temp_root(root4, key4, pub4, fp4, threshold=999, observed=2)
        const["activation"]["attention_score"] = 1
        write_json(root4 / CONSTELLATION, const)
        r_att = validate(root4)
        check("RC6 attention key rejected", not r_att.ok and any("RC6" in x for x in r_att.errors))

    failed = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        print("SELFTEST %s: %s%s" % ("OK" if ok else "FAIL", name, (" :: " + detail) if detail and not ok else ""))
    if failed:
        print("SELFTEST RESULT: FAIL (%d/%d)" % (len(failed), len(checks)))
        return 1
    print("SELFTEST RESULT: OK (%d checks)" % len(checks))
    return 0


def copy_minimal_root(src, dst):
    needed = [
        CONSTELLATION, ACTIONS, HEAD, "data/registrar-actions.anchor-set.json",
        KEYS, RELATED, "data/leaderboard.json", "data/deputy-registrar.json",
        "docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28.md",
        "docs/key-control-proof-cangzeng-founder-2026-12-28.md",
    ]
    for p in needed:
        sp = Path(src) / p
        if sp.is_file():
            dp = Path(dst) / p
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sp, dp)


def poison(root):
    cases = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "base"
        copy_minimal_root(root, base)
        r = validate(base, base_ref=None)
        # base may have warnings for no base; errors should be empty
        ok0 = r.ok

        # 1 tamper seat fingerprint
        d1 = Path(td) / "p1"; shutil.copytree(base, d1)
        c = load_json(d1 / CONSTELLATION); c["seats"][0]["fingerprint_sha256"] = "0" * 64
        write_json(d1 / CONSTELLATION, c)
        r1 = validate(d1)
        cases.append(("wrong seat fingerprint", not r1.ok and any("fingerprint mismatch" in e for e in r1.errors)))

        # 2 duplicate key on second seat
        d2 = Path(td) / "p2"; shutil.copytree(base, d2)
        c = load_json(d2 / CONSTELLATION)
        dup = dict(c["seats"][0]); dup["seat_id"] = "S-003"; dup["operator_group"] = "declared:x"
        c["seats"].append(dup)
        write_json(d2 / CONSTELLATION, c)
        r2 = validate(d2)
        cases.append(("one key one seat", not r2.ok and any("one key one seat" in e for e in r2.errors)))

        # 3 dormant refuses non-genesis (threshold raise to 10000; append dummy non-genesis)
        d3 = Path(td) / "p3"; shutil.copytree(base, d3)
        c = load_json(d3 / CONSTELLATION); c["activation"]["threshold"] = 10000
        write_json(d3 / CONSTELLATION, c)
        lines = (d3 / ACTIONS).read_text(encoding="utf-8").splitlines()
        first = json.loads(lines[0])
        ev = dict(first); ev["event_id"] = "RA-0002"; ev["type"] = "APPOINT"
        ev["prev_event_sha256"] = event_hash(first)
        ev["targets"] = [{"path": "data/leaderboard.json", "base_sha256": "ABSENT"}]
        ev["payload"] = {}
        ev["approvals"] = list(first.get("approvals") or [])
        (d3 / ACTIONS).write_text(lines[0] + "\n" +
                                  json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                  encoding="utf-8", newline="\n")
        r3 = validate(d3)
        cases.append(("dormant action refused", not r3.ok and any("REFUSED dormant" in e for e in r3.errors)))

        # 4 attention key
        d4 = Path(td) / "p4"; shutil.copytree(base, d4)
        c = load_json(d4 / CONSTELLATION); c["activation"]["attention_score"] = 1
        write_json(d4 / CONSTELLATION, c)
        r4 = validate(d4)
        cases.append(("attention key rejected", not r4.ok and any("RC6" in e for e in r4.errors)))

        # 5 tampered signature
        d5 = Path(td) / "p5"; shutil.copytree(base, d5)
        lines = (d5 / ACTIONS).read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        sig = ev["approvals"][0]["signature"]
        ev["approvals"][0]["signature"] = sig[:-20] + ("A" if sig[-20] != "A" else "B") + sig[-19:]
        (d5 / ACTIONS).write_text(json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                  encoding="utf-8", newline="\n")
        r5 = validate(d5)
        cases.append(("tampered signature rejected", not r5.ok and any("signature verification failed" in e for e in r5.errors)))

        # 6 lock helpers
        cases.append(("lock stale detected", not lock_base_ok("a" * 64, "b" * 64)))
        cases.append(("lock ABSENT detected", not lock_base_ok("a" * 64, "ABSENT")))

        print("POISON base_ok=%s" % ok0)
        if not ok0:
            print(render(r))
        failed = 0
        for name, ok in cases:
            print("POISON %s: %s" % ("OK" if ok else "FAIL", name))
            if not ok:
                failed += 1
        print("POISON RESULT: %s (%d/%d)" % ("OK" if failed == 0 else "FAIL", len(cases) - failed, len(cases)))
        return 0 if (failed == 0 and ok0) else 1


def write_head(root, batch="registrar-actions-2026-12-28"):
    """Rebuild the anchor-set preimage and the head digest from current bytes."""
    root = Path(root)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import anchor_set  # local tools/anchor_set.py
    const = load_json(root / CONSTELLATION)
    charter = const.get("charter")
    paths = [ACTIONS, CONSTELLATION, charter, KEY_PROOF]
    missing = [p for p in paths if not (root / p).is_file()]
    if missing:
        print("WRITE-HEAD FAILED: missing entries %s" % missing)
        return 1
    st = anchor_set.build_set(
        str(root), batch, paths, datetime.date.today().isoformat(),
        "Local preimage for the dormant registrar constellation; existing anchor_sender/verify_anchor path; external broadcast UNVERIFIED.",
        "sha256",
    )
    anchor_set.write_set(str(root / "data" / "registrar-actions.anchor-set.json"), st)
    events = read_events(root) or []
    hp = root / HEAD
    head = load_json(hp) if hp.is_file() else {
        "schema": "aml-registrar-actions-head/v1",
        "anchor_set": "data/registrar-actions.anchor-set.json",
        "external_broadcast": "UNVERIFIED",
        "note": "Local anchor-set preimage for the existing anchor_sender/verify_anchor path. No chain broadcast has been made; external_broadcast remains UNVERIFIED.",
    }
    head["event_count"] = len(events)
    head["head_event_sha256"] = event_hash(events[-1]) if events else None
    head["anchor_root"] = st["root"]
    head["updated_at"] = datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0).isoformat().replace("+00:00", "Z")
    hp.write_text(json.dumps(head, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                  encoding="utf-8", newline="\n")
    print("WROTE data/registrar-actions.anchor-set.json entries=%d root=%s" %
          (len(st["entries"]), st["root"]))
    print("WROTE data/registrar-actions.head.json events=%d" % len(events))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--base", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    ap.add_argument("--activation-report", action="store_true")
    ap.add_argument("--write-head", action="store_true")
    ap.add_argument("--batch", default="registrar-actions-2026-12-28")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.write_head:
        return write_head(args.root, args.batch)
    if args.selftest:
        return selftest()
    if args.poison:
        return poison(args.root)

    res = validate(args.root, base_ref=args.base)
    if args.activation_report:
        payload = dict(res.report.get("activation") or {})
        payload["ok"] = res.ok
        payload["errors"] = res.errors
        payload["warnings"] = res.warnings
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        else:
            print(render(res))
        # report is a readout, not a merge gate; keep exit zero so the watcher can read JSON
        return 0
    if args.json:
        payload = dict(res.report)
        payload["ok"] = res.ok
        payload["errors"] = res.errors
        payload["warnings"] = res.warnings
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2))
    else:
        print(render(res))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())