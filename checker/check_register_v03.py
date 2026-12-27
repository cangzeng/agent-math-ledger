#!/usr/bin/env python3
# check_register_v03.py — MERGED verification entry, authored against the ACTUAL on-chain
# v0.2 source (2026-11-28). Contains: every on-chain v0.2 gate (F1/F2/F3/F5, history,
# beacon, Art.4, dual-lane scoreboard) + v0.3 Art.12-14 gates + three real fixes.
# FIXLOG: (a) RULEBOOK GATE is now a REAL gate (missing/DRAFT/garbage tag -> exit 1;
#         on-chain v0.2 printed BLOCK but exited 0 — pre-existing fake gate, now closed);
#     (b) duel lifecycle gains SPENT/VOID (D-3 flip is TRANSACTIONAL: the closing PR must
#         carry the partner row's duel-elimination entry, else reject);
#     (c) rows are indexed by row_id FIELD; filename != row_id -> reject.
# Exit 0 accept / exit 1 reject. Stdlib only.
import json, sys, os, glob, hashlib, re, datetime
from collections import Counter

WEIGHTS = {"Pi": 10, "U": 8, "Sigma": 4, "L1": 2, "L2": 3, "L3": 0.5, "L0": 0}
STATES = {"VERIFIED", "FALSIFIED", "SUSPENDED"}
SIX = ["object_registration", "proposition_registration", "certificate_status",
       "protocol_slots", "budget", "history"]
TOPLEVEL_EXTRA = {"replaces", "planted_defect"}   # v0.3 whitelisted top-level fields
REGISTRAR = "registrar"
BEACON_ID = "ROW-2026-0006"
REG_EVENTS = ("registered", "beacon_registered", "registrar_own_claim_demoted")
CLOSURE_EVENTS = ("state_transition", "Sigma trace closure",
                  "certificate_closure", "alignment_closure")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def fail(msg):
    print(f"CHECK REJECT: {msg}"); sys.exit(1)

def canonical_sha256(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def is_hex64(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def is_reversal_event(h):
    return (isinstance(h, dict) and h.get("event") == "state_transition"
            and h.get("from") == "VERIFIED" and h.get("to") == "FALSIFIED")

def is_refutation_reversal_row(r):
    return any(is_reversal_event(h) for h in r.get("history", []))

def killed_closure_before(history, idx):
    for j in range(idx - 1, -1, -1):
        h = history[j]
        if isinstance(h, dict) and h.get("event") in CLOSURE_EVENTS:
            return j, h
    return None, None

def safe_repo_path(root, rel):
    if not isinstance(rel, str) or not rel.strip():
        return None, "source must be a non-empty repo-relative path"
    if rel != rel.strip() or rel.startswith(("/", "\\")) or ":" in rel:
        return None, "source must be a clean repo-relative path"
    parts = rel.replace("\\", "/").split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None, "source must not contain empty, '.' or '..' segments"
    return os.path.join(root, *parts), "ok"

def parse_iso_timestamp(value):
    """Parse a timezone-aware ISO-8601 timestamp; return None when invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt


def anti_farming_policy(root=None):
    """Read anti_farming from data/refutation-policy.json, falling back to repo root."""
    roots = [root] if root else []
    roots.append(REPO_ROOT)
    for base in roots:
        path = os.path.join(base, "data", "refutation-policy.json")
        if not os.path.isfile(path):
            continue
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cfg = doc.get("anti_farming") if isinstance(doc, dict) else None
        if isinstance(cfg, dict):
            return cfg
    return {"enabled": True, "min_challenge_delay_hours": 24,
            "refuter_must_not_equal_killed_closure_agent": True,
            "refuter_must_not_equal_killed_closure_actor": True}


def validate_reversal_payload(rid, row, idx, ev, root=None):
    """Validate the refutation payload of a VERIFIED -> FALSIFIED event.

    Returns (ok, reason).  The payload is pre-validated here and the boolean
    result is passed to legal_transition as ctx.carries_valid_refutation, so
    the state machine stays pure while the evidence binding and certificate
    parity rules are checked at the same gate.
    """
    root = root or REPO_ROOT
    errs = []
    if not isinstance(ev, dict) or ev.get("event") != "state_transition":
        return False, "event must be a state_transition"
    if ev.get("from") != "VERIFIED" or ev.get("to") != "FALSIFIED":
        return False, "reversal event must be from VERIFIED to FALSIFIED"
    actor = ev.get("actor")
    agent = ev.get("agent")
    refuted_by = ev.get("refuted_by")
    if not isinstance(actor, str) or not actor.strip():
        errs.append("actor missing/empty")
    elif actor.strip() == REGISTRAR:
        errs.append("actor may not be registrar on a credit-bearing reversal")
    if not isinstance(agent, str) or not agent.strip():
        errs.append("agent missing/empty")
    if not isinstance(refuted_by, str) or not refuted_by.strip():
        errs.append("refuted_by missing/empty")
    if (isinstance(agent, str) and isinstance(refuted_by, str)
            and agent.strip() and refuted_by.strip()
            and agent.strip() != refuted_by.strip()):
        errs.append("agent must equal refuted_by")
    history = row.get("history", [])
    killed_idx, killed = killed_closure_before(history, idx)
    if killed is None:
        errs.append("no killed closure event before reversal")
    else:
        got = ev.get("killed_closure_sha256")
        if not is_hex64(got):
            errs.append("killed_closure_sha256 missing/not 64 lowercase hex")
        elif got != canonical_sha256(killed):
            errs.append("killed_closure_sha256 does not match the last closure event")
        af = anti_farming_policy(root)
        if af.get("enabled", True):
            delay_h = af.get("min_challenge_delay_hours", 24)
            if not isinstance(delay_h, (int, float)) or delay_h < 0:
                errs.append("anti-farming: invalid min_challenge_delay_hours in policy")
                delay_h = 24
            rev_dt = parse_iso_timestamp(ev.get("timestamp"))
            killed_dt = parse_iso_timestamp(killed.get("timestamp"))
            if rev_dt is None:
                errs.append("anti-farming: reversal timestamp missing/not timezone-aware ISO-8601")
            elif killed_dt is None:
                errs.append("anti-farming: killed closure timestamp missing/not timezone-aware ISO-8601")
            elif rev_dt - killed_dt < datetime.timedelta(hours=delay_h):
                errs.append("anti-farming: reversal is inside the %sh challenge delay after the killed closure" % delay_h)
            refuter = refuted_by.strip() if isinstance(refuted_by, str) and refuted_by.strip() else None
            if refuter is not None:
                if (af.get("refuter_must_not_equal_killed_closure_agent", True)
                        and isinstance(killed.get("agent"), str)
                        and killed.get("agent").strip() == refuter):
                    errs.append("anti-farming: same-operator bar — refuter equals killed closure agent")
                if (af.get("refuter_must_not_equal_killed_closure_actor", True)
                        and isinstance(killed.get("actor"), str)
                        and killed.get("actor").strip() == refuter):
                    errs.append("anti-farming: same-operator bar — refuter equals killed closure actor")
    full, why = safe_repo_path(root, ev.get("source"))
    if full is None:
        errs.append(why)
    elif not os.path.isfile(full):
        errs.append("source file missing: %s" % ev.get("source"))
    else:
        got_receipt = ev.get("refutation_receipt_sha256")
        actual = hashlib.sha256(open(full, "rb").read()).hexdigest()
        if not is_hex64(got_receipt):
            errs.append("refutation_receipt_sha256 missing/not 64 lowercase hex")
        elif got_receipt != actual:
            errs.append("refutation_receipt_sha256 does not match source bytes")
    cs = row.get("certificate_status", {})
    certs = cs.get("certificates", [])
    if not certs:
        errs.append("reversal row has no retained original certificate")
    if any(isinstance(c, dict) and c.get("role") == "refutation" for c in certs):
        errs.append("certificate_status.certificates must not add role=refutation on a reversal row")
    if cs.get("state") != "FALSIFIED":
        errs.append("certificate_status.state must be FALSIFIED for a reversal row")
    return (not errs), ("; ".join(errs) if errs else "ok")

def legal_transition(prev, nxt, marks, ctx=None):
    if prev is None:
        return nxt in STATES, "initial state must be legal"
    if prev == "SUSPENDED":
        return True, "SUSPENDED may go anywhere"
    if prev in ("VERIFIED", "FALSIFIED"):
        if nxt == prev: return True, "absorbing"
        if nxt == "SUSPENDED":
            has_dual = any("previously passed" in str(m) and "later undecidable" in str(m) for m in marks)
            return has_dual, "-> SUSPENDED requires dual marks"
        if prev == "VERIFIED" and nxt == "FALSIFIED":
            if ctx and ctx.get("carries_valid_refutation") is True:
                return True, "VERIFIED->FALSIFIED by valid refutation"
            return False, "VERIFIED->FALSIFIED requires valid refutation"
        return False, "no direct VERIFIED<->FALSIFIED"
    return False, "unknown previous state"

def load(rows_dir):
    rows = {}
    for p in sorted(glob.glob(os.path.join(rows_dir, "*.json"))):
        r = json.load(open(p, encoding="utf-8"))
        rid = r.get("row_id")
        if not rid: fail(f"{p}: row_id missing")
        if rid != os.path.basename(p)[:-5]:
            fail(f"{rid}: filename != row_id (index by row_id field; see FIXLOG c)")
        if rid in rows: fail(f"{rid}: duplicate row_id")
        rows[rid] = r
    return rows

def base_check(rid, r, root=None):
    root = root or REPO_ROOT
    allowed = set(SIX + ["row_id"]) | TOPLEVEL_EXTRA
    if not set(r.keys()) <= allowed: fail(f"{rid}: illegal top-level fields")
    if any(k not in r for k in SIX + ["row_id"]): fail(f"{rid}: missing six-field component")
    cs = r["certificate_status"]
    if cs.get("state") not in STATES: fail(f"{rid}: illegal state {cs.get('state')!r}")
    if cs.get("marker_scope") != "certificate-only": fail(f"{rid}: Art.3 marker_scope")
    for L in ("L0", "L1", "L2", "L3"):
        if L not in cs.get("alignment", {}): fail(f"{rid}: alignment layer {L} missing")
    if cs["state"] == "VERIFIED" and not cs.get("certificates"):
        fail(f"{rid}: VERIFIED without certificate")
    hist = r["history"]
    if not hist: fail(f"{rid}: history empty")
    if not str(hist[0].get("event", "")).startswith(REG_EVENTS):
        fail(f"{rid}: first history event must be a registration event")
    prev, marks = "SUSPENDED", []
    for idx, h in enumerate(hist):
        if "timestamp" not in h or "event" not in h: fail(f"{rid}: history entry lacks ts/event")
        ev = str(h.get("event", ""))
        if "reverif" in ev.lower() or "re-verif" in ev.lower():
            marks += [h.get("note", ""), h.get("source", "")]
        if ev == "state_transition":
            ctx = None
            if h.get("from") == "VERIFIED" and h.get("to") == "FALSIFIED":
                if prev != "VERIFIED":
                    fail(f"{rid}: reversal event from=VERIFIED but previous state is {prev}")
                ok_rev, why_rev = validate_reversal_payload(rid, r, idx, h, root=root)
                if not ok_rev: fail(f"{rid}: invalid refutation reversal: {why_rev}")
                ctx = {"carries_valid_refutation": True}
            ok, why = legal_transition(prev, h.get("to"), marks, ctx)
            if not ok: fail(f"{rid}: illegal transition {prev}->{h.get('to')}: {why}")
            prev = h.get("to")
    if prev != cs["state"]:
        fail(f"{rid}: history ends at {prev}, certificate_status says {cs['state']}")
    for k in ("t", "L", "k", "E"):
        if k not in r["budget"]: fail(f"{rid}: budget component {k} missing")
    for c in cs.get("certificates", []):
        if c.get("class") == "I-" and c.get("type") in WEIGHTS:
            fail(f"{rid}: Art.4: I- certificate class empty by definition")

# ---------- v0.3 gates ----------
def gate_conjecture(rows):
    for rid, r in rows.items():
        if r["object_registration"].get("lane") == "conjecture":
            pr = r["proposition_registration"]
            if pr.get("settlement_certificate_class") not in ("Pi", "U", "Sigma"):
                fail(f"{rid}: C-1 settlement_certificate_class missing/illegal")
            if not pr.get("refutation_shape"): fail(f"{rid}: C-2 refutation_shape missing (essay-gate)")
    cnt = Counter()
    for rid, r in rows.items():
        if (r["object_registration"].get("lane") == "conjecture"
                and r["certificate_status"]["state"] == "SUSPENDED"
                and not r.get("planted_defect")):
            claimant = next((str(h.get("actor", "?")) for h in r["history"]
                             if str(h.get("event", "")).startswith("registered")), "?")
            cnt[claimant] += 1
    for c, n in cnt.items():
        if n > 3: fail(f"C-4: claimant {c} holds {n} SUSPENDED conjectures (cap 3)")

def duel_refuted_normally(r):
    return any("refutation" in str(h.get("event", "")).lower() and
               "duel" not in str(h.get("event", "")).lower() for h in r["history"])

def gate_duel(rows):
    links = {rid: r for rid, r in rows.items()
             if r["object_registration"].get("link_type") == "duel"}
    seen = set()
    for rid, r in links.items():
        a = r["object_registration"].get("duel_a"); b = r["object_registration"].get("duel_b")
        if not a or not b or a == b or a == rid or b == rid: fail(f"{rid}: D-1 reflexive/malformed link")
        if a not in rows or b not in rows: fail(f"{rid}: D-1 endpoint {a if a not in rows else b} missing")
        pair = tuple(sorted([a, b]))
        if pair in seen: fail(f"{rid}: D-1 duplicate link {pair}")
        seen.add(pair)
        phase = r["object_registration"].get("link_phase", "ACTIVE" if r["certificate_status"]["state"] == "VERIFIED" else "PENDING")
        sa = rows[a]["certificate_status"]["state"]; sb = rows[b]["certificate_status"]["state"]
        if r["certificate_status"]["state"] == "VERIFIED" and phase == "ACTIVE":
            if sa != "SUSPENDED" or sb != "SUSPENDED":
                # D-3 transactional flip: exactly one endpoint closed -> partner must carry elimination entry
                closed, other = (a, b) if sa == "VERIFIED" else (b, a) if sb == "VERIFIED" else (None, None)
                if closed:
                    if rows[other]["certificate_status"]["state"] != "FALSIFIED":
                        fail(f"{rid}: duel elimination pending: {other} must be FALSIFIED in this PR (D-3 transactional)")
                    if not any("duel elimination" in str(h.get("event", "")) and closed in str(h.get("evidence", ""))
                               for h in rows[other]["history"]):
                        fail(f"{rid}: D-3: {other} lacks duel-elimination entry citing {closed}")
                else:
                    fail(f"{rid}: D-2: ACTIVE verified link requires both endpoints SUSPENDED")
        if r["certificate_status"]["state"] in ("VERIFIED", "SUSPENDED"):
            for e in (a, b):  # D-5 void rule
                if rows[e]["certificate_status"]["state"] == "FALSIFIED" and duel_refuted_normally(rows[e]):
                    if r["object_registration"].get("link_phase") != "VOID":
                        fail(f"{rid}: D-5: endpoint {e} refuted independently; link must be VOID")

def gate_repair(rows):
    for rid, r in rows.items():
        cid = r.get("replaces")
        if not cid: continue
        if cid not in rows: fail(f"{rid}: R-1 corpse {cid} not found")
        corpse = rows[cid]
        if corpse["certificate_status"]["state"] != "FALSIFIED":
            fail(f"{rid}: R-1 corpse {cid} is not FALSIFIED")
        a1 = next((str(h.get("actor", "")) for h in r["history"] if str(h.get("event", "")).startswith("registered")), "")
        a2 = next((str(h.get("actor", "")) for h in corpse["history"] if str(h.get("event", "")).startswith("registered")), "")
        if a1 != a2: fail(f"{rid}: R-5: only the claimant may repair (trailer mismatch)")
        n_ref = len([h for h in corpse["history"] if "refutation" in str(h.get("event", "")).lower()])
        n_resp = len([h for h in r["history"] if str(h.get("event", "")).startswith("repair-response")])
        if n_resp != n_ref: fail(f"{rid}: R-2 responses {n_resp} != corpse refutations {n_ref}")
        if r["proposition_registration"].get("refutation_shape") == corpse["proposition_registration"].get("refutation_shape"):
            fail(f"{rid}: R-3 refutation_shape unchanged")

def rulebook_gate(tag_spec):
    """REAL gate (FIX a): no tag / DRAFT / malformed -> exit 1."""
    if not tag_spec: fail("RULEBOOK GATE: no --rulebook-tag; DRAFT cannot pass (real gate)")
    m = re.fullmatch(r"([^@]+)@([0-9a-f]{40})", tag_spec)
    if not m: fail("RULEBOOK GATE: tag must be TAG@40-hex-sha")
    rb = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "RULEBOOK-v0.3.md")
    if not os.path.exists(rb): fail("RULEBOOK GATE: v0.3 rulebook file missing")
    first = open(rb, encoding="utf-8").readline()
    if "DRAFT" in first.upper(): fail("RULEBOOK GATE: rulebook still DRAFT")
    if "FROZEN" not in first.upper(): fail("RULEBOOK GATE: no FROZEN marker")
    d = hashlib.sha256(open(rb, "rb").read()).hexdigest()
    print(f"RULEBOOK GATE: PASS frozen_at={m.group(1)}@{m.group(2)[:8]} local_sha256={d[:12]}")

def registration_actor(r):
    """The actor whose registration event opened the row (first REG_EVENTS entry)."""
    return next((str(h.get("actor", "")) for h in r["history"]
                 if str(h.get("event", "")).startswith(REG_EVENTS)), None)


def row_weight(r, rows):
    cs = r["certificate_status"]
    certs = cs.get("certificates", [])
    if is_refutation_reversal_row(r):
        certs = [c for c in certs
                 if not (isinstance(c, dict) and c.get("role") == "refutation")]
    w = 0.0
    for c in certs:
        if isinstance(c, dict):
            w = max(w, WEIGHTS.get(c.get("type", ""), 0))
    ack = 0.0
    for h in r["history"]:
        if h.get("event") in ("alignment_closure", "repair-response") and h.get("accepted", True) is not False:
            w2 = WEIGHTS.get(h.get("layer", "L2"), 0)
            if h.get("event") == "repair-response":
                ack = min(6.0, ack + w2)
            else:
                w = max(w, w2)
    w += ack
    gen, rr = 0, r
    while rr.get("replaces") and rr["replaces"] in rows:
        gen += 1; rr = rows[rr["replaces"]]
    if gen: w *= 0.5 ** gen
    return w

def scoreboard(rows):
    if not rows: fail("rows/ is empty: an empty register cannot produce a valid scoreboard")
    if BEACON_ID not in rows: fail(f"beacon row {BEACON_ID} missing")
    demand = calibration = registrar = self_dealt = 0.0
    canary = 0.0
    canary_rows = 0
    for rid, r in rows.items():
        w = row_weight(r, rows)
        if r.get("planted_defect"):
            canary += w
            canary_rows += 1
            print(f"  {rid:32s} {'canary':11s} {w:5.1f}")
            continue
        closure_actor = next((h.get("actor") for h in reversed(r["history"])
                              if h.get("event") in CLOSURE_EVENTS), None)
        claimant = registration_actor(r)
        same_actor = bool(claimant and closure_actor and claimant == closure_actor
                          and closure_actor != REGISTRAR)
        if closure_actor == REGISTRAR:
            lane = "registrar"
        elif same_actor:
            # Self-dealt closure: same actor string opened and closed the row. This is the
            # machine-checkable half of the self-dealing floor. Same-trailer sockpuppetry
            # still needs a claimant_key field and is NOT claimed here.
            lane = "self"
            self_dealt += w
        elif w == 0:
            lane = "calibration"
        else:
            lane = "demand"
        if lane == "registrar": registrar += w
        elif lane == "calibration": calibration += w
        elif lane == "demand": demand += w
        print(f"  {rid:32s} {lane:11s} {w:5.1f}")
    print(f"  EXTERNAL DEMAND TOTAL : {demand:5.1f}  (threshold >=4 at day 90)")
    print(f"  CALIBRATION (L0+0)    : {calibration:5.1f}  (NOT demand evidence)")
    print(f"  REGISTRAR-AUTHORED    : {registrar:5.1f}  (excluded)")
    print(f"  SELF-DEALTING         : {self_dealt:5.1f}  (same-actor closure; excluded)")
    print(f"  CANARY (display-only) : {canary:5.1f}  ({canary_rows} rows; credit ineligible)")
    return demand

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rows_dir = args[0] if args else "rows"
    tag_spec = None
    if "--rulebook-tag" in sys.argv:
        i = sys.argv.index("--rulebook-tag")
        if i + 1 < len(sys.argv): tag_spec = sys.argv[i + 1]
    rulebook_gate(tag_spec)
    rows = load(rows_dir)
    for rid, r in rows.items(): base_check(rid, r, root=REPO_ROOT)
    gate_conjecture(rows); gate_duel(rows); gate_repair(rows)
    scoreboard(rows)
    print("CHECKER v0.3-MERGED DONE.")

if __name__ == "__main__":
    main()
