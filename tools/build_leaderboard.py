#!/usr/bin/env python3
"""build_leaderboard.py — render the external-closure leaderboard from the checker's own output.

The board is a read-only projection of the demand account. It owns no data:

  * per-row lanes and weights are parsed from the merged checker's stdout
    (checker/check_register_v03.py rows --rulebook-tag <tag>);
  * each demand row's actor is the `agent` of the last closure event in that row's
    history (the same event list the checker uses to pick closure_actor);
  * registry/related-actors.json: an actor declared related is listed and credited 0
    (its closures are zeroed under Art.9: registry-lane is display only, never demand);
  * data/keys-registry.json: attribution class, and filing refs used as receipts;
  * data/external-receipts.json: register-maintained reproductions and closure pointers;
  * data/external-rejections.json: register-maintained rejections (on record, zero credit).

Ranking rule — one axis only: weighted_credit desc, then rows_closed desc, then actor asc.
No composite score. No weights are written in this file: every weight is read from the
checker output. No attention signal (stars, forks, views, likes, dwell time) is read or
printed. Art.15 forbids attention-derived lists; this is a settlement statement — its rows
sum to the Demand line the checker prints (asserted below; a mismatch refuses to write).

Usage:
  python tools/build_leaderboard.py --rulebook-tag v0.3-rulebook@<40-hex>
      rebuild data/leaderboard.json, the Register Summary and the LEADERBOARD block of index.html
  python tools/build_leaderboard.py --rulebook-tag ... --check
      rebuild in memory and compare; exit 1 if the files on disk differ (writes nothing)
  python tools/build_leaderboard.py --rulebook-tag ... --poison
      end-to-end poison fixture in a temp copy of rows/ (writes nothing)
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

CHECKER_REL = "checker/check_register_v03.py"
ROWS_REL = "rows"
RELATED_REL = "registry/related-actors.json"
KEYS_REL = "data/keys-registry.json"
RECEIPTS_REL = "data/external-receipts.json"
REJECTIONS_REL = "data/external-rejections.json"
POLICY_REL = "data/refutation-policy.json"
EXTFC_CARDS_REL = "external-deepmind/cards.json"
EXTFC_SUBMISSIONS_REL = "submissions"
EXTFC_S2_WEIGHT = Decimal("10.0")
LEADERBOARD_REL = "data/leaderboard.json"
INDEX_REL = "index.html"

ROW_RE = re.compile(r"^\s{2}(ROW-\d{4}-\d{4})\s+(demand|calibration|registrar|self)\s+([\d.]+)\s*$")
LANE_TOTALS = ("EXTERNAL DEMAND TOTAL", "CALIBRATION (L0+0)", "REGISTRAR-AUTHORED", "SELF-DEALTING")
DONE_MARKER = "CHECKER v0.3-MERGED DONE."
CLOSURE_EVENTS = ("state_transition", "Sigma trace closure",
                  "certificate_closure", "alignment_closure")

MARK_BEGIN = "<!-- LEADERBOARD:BEGIN -->"
MARK_END = "<!-- LEADERBOARD:END -->"
SUMMARY_BEGIN = "<!-- SUMMARY:BEGIN -->"
SUMMARY_END = "<!-- SUMMARY:END -->"
ENV_BEGIN = "<!-- ENV:BEGIN -->"
ENV_END = "<!-- ENV:END -->"
ACTIVITY_LIMIT = 20

RANKING_RULE = ("external weighted closures only | registrar-lane 0 | "
                "refutation parity | frozen weights")
FOOTER_LINE = ("Ranked by frozen external weights. Registrar-lane: 0. "
               "Refutation ranks with a pass. Rejections on record, not on credit.")
PR_RE = re.compile(r"^([^/\s]+)/([^#\s]+)#(\d+)$")

ALLOWED_ROW_FIELDS = {
    "rank", "actor", "weighted_credit", "rows_closed", "falsified", "refuted",
    "reproductions", "attribution_class", "custody_class", "independent_actor",
    "receipts", "row_ids", "related_actor", "credit_zeroed_art9",
}


def fail(msg):
    sys.stderr.write("REFUSED: " + msg + "\n")
    raise SystemExit(2)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def dump_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


# --------------------------------------------------------------------------- checker

def run_checker(root, tag, rows_path=None):
    rows_path = rows_path or os.path.join(root, ROWS_REL)
    cmd = [sys.executable, os.path.join(root, CHECKER_REL), rows_path,
           "--rulebook-tag", tag]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        fail("checker exited %d:\n%s" % (r.returncode, out[-2000:]))
    if DONE_MARKER not in out:
        fail("checker did not reach its completion marker; no leaderboard written")
    parsed = []
    for line in out.splitlines():
        m = ROW_RE.match(line)
        if m:
            parsed.append((m.group(1), m.group(2), Decimal(m.group(3))))
    totals = {}
    for line in out.splitlines():
        for k in LANE_TOTALS:
            if line.strip().startswith(k):
                mm = re.search(r":\s*([\d.]+)", line)
                if mm:
                    totals[k] = Decimal(mm.group(1))
    if len(totals) != len(LANE_TOTALS):
        fail("could not parse 4 lane totals from checker output: %r" % sorted(totals))
    if not parsed:
        fail("parsed no per-row lines from checker output")
    return out, parsed, totals


def row_facts(rows_path, parsed):
    """One fact per demand row: weight (from checker) + closure agent (from the row)."""
    facts = []
    for rid, lane, w in parsed:
        if lane != "demand":
            continue
        row = load_json(os.path.join(rows_path, rid + ".json"))
        if row.get("planted_defect"):
            fail("canary row %s (planted_defect) appeared in demand lanes" % rid)
        ev = None
        for h in reversed(row.get("history", [])):
            if h.get("event") in CLOSURE_EVENTS:
                ev = h
                break
        if ev is None:
            fail("demand row %s has no closure event in history" % rid)
        agent = ev.get("agent")
        if not agent:
            fail("demand row %s closure event has no agent" % rid)
        state = (row.get("certificate_status") or {}).get("state")
        refuted = any(
            isinstance(h, dict) and h.get("event") == "state_transition"
            and h.get("from") == "VERIFIED" and h.get("to") == "FALSIFIED"
            for h in row.get("history", []))
        facts.append({"row_id": rid, "weight": w, "agent": agent,
                      "state": state, "timestamp": ev.get("timestamp"),
                      "refuted": refuted})
    return facts


# --------------------------------------------------------------------------- aggregation

def blank_bucket(actor, related):
    return {"actor": actor, "credit": Decimal(0), "zeroed": Decimal(0),
            "rows_closed": 0, "falsified": 0, "refuted": 0, "row_ids": [],
            "ext_fc_ids": [],
            "related": actor in related,
            "reproductions": [], "closure_receipts": [], "method_receipts": [],
            "method_delta_receipts": [], "rejections": [],
            "pr_refs": []}


def ext_fc_closed_facts(root, keys_doc):
    """CLOSED EXT-FC-S2 cards as external demand facts (+10.0 each).

    The ledger of record for the card is external-deepmind/cards.json; the
    actor comes from submissions/<card_id>/origin.json submitter and must
    resolve against data/keys-registry.json.  A CLOSED card without a
    verified_by=lean closure record is refused (structure-only never credits).
    """
    path = os.path.join(root, EXTFC_CARDS_REL)
    if not os.path.isfile(path):
        return []
    doc = load_json(path)
    facts = []
    seen = set()
    for card in doc.get("cards", []):
        if card.get("state") != "CLOSED":
            continue
        cid = card.get("card_id")
        if not cid:
            fail("EXT-FC closed card without card_id")
        if cid in seen:
            fail("duplicate EXT-FC closed card id %s" % cid)
        seen.add(cid)
        closure = card.get("closure") or {}
        if closure.get("verified_by") != "lean":
            fail("EXT-FC card %s is CLOSED but closure.verified_by=%r; "
                 "lane refuses non-lean closure" % (cid, closure.get("verified_by")))
        origin_path = os.path.join(root, EXTFC_SUBMISSIONS_REL, cid, "origin.json")
        if not os.path.isfile(origin_path):
            fail("EXT-FC closed card %s has no submissions/%s/origin.json" % (cid, cid))
        origin = load_json(origin_path)
        if origin.get("card_id") != cid:
            fail("EXT-FC card %s origin.card_id=%r mismatch" % (cid, origin.get("card_id")))
        submitter = origin.get("submitter")
        if not submitter:
            fail("EXT-FC card %s origin.json has no submitter" % cid)
        if not keys_for(submitter, keys_doc):
            fail("EXT-FC S2 submitter %s for %s has no keys-registry entry" % (submitter, cid))
        facts.append({
            "row_id": cid,
            "weight": EXTFC_S2_WEIGHT,
            "agent": submitter,
            "state": "CLOSED",
            "timestamp": closure.get("judged_at"),
            "kind": "ext-fc-s2",
        })
    return sorted(facts, key=lambda x: x["row_id"])


def apply_ext_fc(buckets, ext_facts, related):
    for f in ext_facts:
        actor = f["agent"]
        b = buckets.setdefault(actor, blank_bucket(actor, related))
        b["rows_closed"] += 1
        b["row_ids"].append(f["row_id"])
        b["ext_fc_ids"].append(f["row_id"])
        if b["related"]:
            b["zeroed"] += f["weight"]
        else:
            b["credit"] += f["weight"]
    return buckets


def aggregate(facts, related):
    buckets = {}
    for f in sorted(facts, key=lambda x: x["row_id"]):
        actor = f["agent"]
        if actor not in buckets:
            buckets[actor] = blank_bucket(actor, related)
        b = buckets[actor]
        b["rows_closed"] += 1
        b["row_ids"].append(f["row_id"])
        if f["state"] == "FALSIFIED":
            b["falsified"] += 1
        if f.get("refuted"):
            b["refuted"] += 1
        if b["related"]:
            b["zeroed"] += f["weight"]       # Art.9: listed, credited 0
        else:
            b["credit"] += f["weight"]
    return buckets


def attach_external(buckets, receipts_doc, rejections_doc, related):
    for e in receipts_doc.get("receipts", []):
        actor = e.get("actor")
        if not actor:
            fail("external-receipts entry without actor: %r" % (e,))
        b = buckets.setdefault(actor, blank_bucket(actor, related))
        kind = e.get("kind")
        if kind == "reproduction":
            b["reproductions"].append(e)
        elif kind == "closure_receipt":
            b["closure_receipts"].append(e)
        elif kind == "method_receipt":
            # S1-only method note: recorded for visibility, zero closure credit.
            if e.get("receipt_class") == "method_delta":
                b["method_delta_receipts"].append(e)
            else:
                b["method_receipts"].append(e)
        else:
            fail("unknown external-receipts kind %r" % (kind,))
    for e in rejections_doc.get("rejections", []):
        actor = e.get("actor")
        if not actor:
            fail("external-rejections entry without actor: %r" % (e,))
        b = buckets.setdefault(actor, blank_bucket(actor, related))
        b["rejections"].append(e)
    return buckets


def keys_for(actor, keys_doc):
    return [k for k in keys_doc.get("keys", [])
            if str(k.get("key_id", "")).startswith(actor + "-")]


def attribution_class(actor, keys_doc):
    algs = sorted({str(k.get("sig_alg")) for k in keys_for(actor, keys_doc)})
    if not algs:
        # platform account attribution only; no key on file (see docs/ACKNOWLEDGMENT-EXTERNAL-FINDERS.md)
        return "account:github"
    return " + ".join(algs)


def custody_class_for(actor, keys_doc):
    """Derive the actor-level custody class from keys-registry rows.

    Only self_held ed25519 keys whose signing half is not run on registrar hardware
    qualify as independent.  A custodial row is never laundered by extra platform rows.
    """
    ks = keys_for(actor, keys_doc)
    if not ks:
        return "unverified"
    if any(k.get("custody_class") == "registrar_custodial"
           or k.get("git_custody_registrar") is True
           or k.get("held_on_registrar_hardware") is True for k in ks):
        return "registrar_custodial"
    if any(k.get("sig_alg") == "ed25519" and k.get("custody_class") == "self_held"
           and k.get("held_on_registrar_hardware") is False for k in ks):
        return "self_held"
    if any(k.get("sig_alg") == "account:github" for k in ks):
        return "platform_account"
    return "unverified"


def pr_refs_for(actor, keys_doc):
    refs, seen = [], set()
    for k in keys_for(actor, keys_doc):
        for r in (k.get("filing_refs") or []):
            base = str(r).split(" (", 1)[0].strip()
            if base and base not in seen:
                seen.add(base)
                refs.append(base)
    return refs


def method_delta_board(receipts_doc):
    """Separately list zero-credit method_delta receipts by verified speedup."""
    out = []
    for e in receipts_doc.get("receipts", []):
        if e.get("kind") != "method_receipt" or e.get("receipt_class") != "method_delta":
            continue
        out.append({
            "actor": e.get("actor", "?"),
            "ledger": e.get("ledger", "?"),
            "ref": e.get("ref", "?"),
            "url": e.get("url", ""),
            "recorded_at": e.get("recorded_at", "?"),
            "kind": e.get("delta_kind") or e.get("metric") or "method_delta",
            "metric": e.get("metric") or "",
            "baseline_id": e.get("baseline_id") or "",
            "speedup": e.get("speedup"),
            "hardware_fingerprint": e.get("hardware_fingerprint") or "",
            "label": e.get("label") or e.get("ref", "?"),
        })
    out.sort(key=lambda x: (-(float(x["speedup"]) if isinstance(x["speedup"], (int, float)) else -1.0),
                           x["actor"], x["ref"]))
    return out


def receipt_strings(b):
    out = []
    for cid in b.get("ext_fc_ids", []):
        out.append("ext-fc-s2: %s (verified_by: lean)" % cid)
    for e in b["reproductions"]:
        out.append("reproduction: %s %s" % (e.get("ledger", "?"), e.get("ref", "?")))
    for e in b["closure_receipts"]:
        out.append("closure_receipt: %s (merged %s)"
                   % (e.get("ref", "?"), e.get("recorded_at", "?")))
    for e in b.get("method_receipts", []):
        tag = e.get("receipt_class")
        suffix = " [%s]" % tag if tag else ""
        out.append("method_receipt%s: %s %s (zero closure credit)"
                   % (suffix, e.get("ledger", "?"), e.get("ref", "?")))
    for e in b.get("method_delta_receipts", []):
        out.append("method_delta: %s %s (speedup %sx; zero closure credit)"
                   % (e.get("ledger", "?"), e.get("ref", "?"), e.get("speedup", "?")))
    rejected = set()
    for e in b["rejections"]:
        out.append("rejected: %s — %s" % (e.get("pr", "?"), e.get("reason", "?")))
        rejected.add(e.get("pr"))
    for ref in b["pr_refs"]:
        if ref in rejected:
            continue
        out.append(ref)
    return out


def make_rows(buckets, keys_doc):
    order = sorted(buckets.values(),
                   key=lambda b: (-b["credit"], -b["rows_closed"], b["actor"]))
    rows = []
    for i, b in enumerate(order, 1):
        actor = b["actor"]
        b["pr_refs"] = pr_refs_for(actor, keys_doc)
        cc = custody_class_for(actor, keys_doc)
        row = {
            "rank": i,
            "actor": actor,
            "weighted_credit": float(b["credit"]),
            "refuted": b["refuted"],
            "rows_closed": b["rows_closed"],
            "falsified": b["falsified"],
            "reproductions": len(b["reproductions"]),
            "attribution_class": attribution_class(actor, keys_doc),
            "custody_class": cc,
            "independent_actor": cc == "self_held",
            "receipts": receipt_strings(b),
            "row_ids": list(b["row_ids"]),
            "related_actor": bool(b["related"]),
        }
        if b["zeroed"] > 0:
            row["credit_zeroed_art9"] = float(b["zeroed"])
        if set(row) - ALLOWED_ROW_FIELDS:
            fail("unexpected leaderboard field: %r" % sorted(set(row) - ALLOWED_ROW_FIELDS))
        rows.append(row)
    return rows


def as_of_of(facts):
    best = None
    for f in facts:
        ts = f.get("timestamp")
        if not ts:
            continue
        try:
            dt = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            continue
        key = (dt, str(ts))
        if best is None or key > best:
            best = key
    return best[1] if best else "unknown"


def row_state_counts(root):
    counts = {}
    rows_dir = os.path.join(root, ROWS_REL)
    for name in sorted(os.listdir(rows_dir)):
        if not re.match(r"^ROW-\d{4}-\d{4}\.json$", name):
            continue
        d = load_json(os.path.join(rows_dir, name))
        state = ((d.get("certificate_status") or {}).get("state")
                 or d.get("state") or "UNKNOWN")
        counts[state] = counts.get(state, 0) + 1
    return counts


def canary_resolved_count(root, policy_doc):
    resolved_states = set(((policy_doc.get("canary") or {}).get("resolved_states") or []))
    count = 0
    rows_dir = os.path.join(root, ROWS_REL)
    for name in sorted(os.listdir(rows_dir)):
        if not re.match(r"^ROW-\d{4}-\d{4}\.json$", name):
            continue
        d = load_json(os.path.join(rows_dir, name))
        if not d.get("planted_defect"):
            continue
        state = ((d.get("certificate_status") or {}).get("state")
                 or d.get("state") or "UNKNOWN")
        if state in resolved_states:
            count += 1
    return count


def load_program_refs(root):
    """Reference-only program index: ids and paths, never state or settlement data."""
    programs_dir = os.path.join(root, "programs")
    entries = []
    if os.path.isdir(programs_dir):
        for name in sorted(os.listdir(programs_dir)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(programs_dir, name)
            if not os.path.isfile(path):
                continue
            try:
                data = load_json(path)
            except SystemExit:
                continue
            if isinstance(data, dict) and isinstance(data.get("program_id"), str):
                entries.append({"program_id": data["program_id"], "path": "programs/" + name})
    entries.sort(key=lambda e: e["program_id"])
    return entries


def compute(root, tag):
    out, parsed, totals = run_checker(root, tag)
    demand_total = totals["EXTERNAL DEMAND TOTAL"]
    facts = row_facts(os.path.join(root, ROWS_REL), parsed)

    rel_doc = load_json(os.path.join(root, RELATED_REL))
    related = {a.get("login") for a in rel_doc.get("actors", []) if a.get("login")}
    keys_doc = load_json(os.path.join(root, KEYS_REL))
    receipts_doc = load_json(os.path.join(root, RECEIPTS_REL))
    rej_doc = load_json(os.path.join(root, REJECTIONS_REL))
    policy_doc = load_json(os.path.join(root, POLICY_REL))

    buckets = aggregate(facts, related)
    attach_external(buckets, receipts_doc, rej_doc, related)

    # ROW demand is still asserted exactly against checker stdout; EXT-FC S2
    # closures are a separate frozen-weight lane (+10.0 per CLOSED card).
    row_total = sum((b["credit"] for b in buckets.values()), Decimal(0))
    row_zeroed = sum((b["zeroed"] for b in buckets.values()), Decimal(0))
    if row_total + row_zeroed != demand_total:
        fail("sum mismatch: sum(row weighted_credit)=%s + related-zeroed=%s != checker Demand total %s"
             % (row_total, row_zeroed, demand_total))
    if row_zeroed != 0:
        fail("related-actor credit zeroed under Art.9 (%s); the board total would differ from the "
             "Demand line — reconcile before writing" % row_zeroed)

    ext_facts = ext_fc_closed_facts(root, keys_doc)
    apply_ext_fc(buckets, ext_facts, related)
    rows = make_rows(buckets, keys_doc)

    ext_credit = sum((f["weight"] for f in ext_facts), Decimal(0))
    total = sum((b["credit"] for b in buckets.values()), Decimal(0))
    zeroed = sum((b["zeroed"] for b in buckets.values()), Decimal(0))
    expected_total = demand_total + ext_credit
    if total + zeroed != expected_total:
        fail("sum mismatch: total credit=%s + zeroed=%s != checker Demand %s + EXT-FC S2 %s "
             "(%d closed x 10.0)"
             % (total, zeroed, demand_total, ext_credit, len(ext_facts)))
    if zeroed != 0:
        fail("related-actor credit zeroed under Art.9 (%s); reconcile before writing" % zeroed)

    custody_summary = {
        "actors_total": len(rows),
        "actors_independent": sum(1 for r in rows if r["custody_class"] == "self_held"),
        "actors_registrar_custodial": sum(1 for r in rows if r["custody_class"] == "registrar_custodial"),
        "actors_platform_or_unverified": sum(1 for r in rows if r["custody_class"] in ("platform_account", "unverified")),
    }
    doc = {
        "schema": "leaderboard/v1",
        "ranking_rule": RANKING_RULE,
        "rulebook_tag": tag,
        "as_of": as_of_of(list(facts) + list(ext_facts)),
        "total_credit": float(total),
        "total_refuted": sum(r["refuted"] for r in rows),
        "demand_total_from_checker": float(demand_total),
        "ext_fc_s2_closed": len(ext_facts),
        "ext_fc_s2_credit": float(ext_credit),
        "canary_resolved": canary_resolved_count(root, policy_doc),
        "related_actor_credit_zeroed": float(zeroed),
        "custody_summary": custody_summary,
        "checker_output_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest(),
        "rows": rows,
        "method_delta_receipts": method_delta_board(receipts_doc),
        "programs": {
            "index": "docs/PROGRAMS.md",
            "amendment": "docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md",
            "note": "reference only: zero closure, credit, demand, reservation, official-shard or CP-pricing authority; authoritative list is docs/PROGRAMS.md",
            "entries": load_program_refs(root),
        },
    }
    return {"doc": doc, "buckets": buckets, "rows": rows, "parsed": parsed,
            "demand_total": demand_total, "total": total, "zeroed": zeroed,
            "ext_facts": ext_facts, "ext_credit": ext_credit,
            "keys_doc": keys_doc, "facts": facts, "receipts_doc": receipts_doc,
            "rejections_doc": rej_doc, "state_counts": row_state_counts(root)}


# --------------------------------------------------------------------------- html

def short_repo(repo):
    if repo.startswith("agent-") and repo.endswith("-ledger"):
        return repo[len("agent-"):-len("-ledger")]
    if repo.endswith("-ledger"):
        return repo[:-len("-ledger")]
    return repo


def pr_refs_html(refs):
    order, groups, other = [], {}, []
    for ref in refs:
        m = PR_RE.match(ref)
        if not m:
            other.append(ref)
            continue
        owner, repo, num = m.group(1), m.group(2), int(m.group(3))
        key = owner + "/" + repo
        if key not in groups:
            groups[key] = []
            order.append(key)
        if num not in groups[key]:
            groups[key].append(num)
    chunks = []
    for key in order:
        owner, repo = key.split("/", 1)
        links = " ".join(
            '<a href="https://github.com/%s/pull/%d">#%d</a>' % (esc(key), n, n)
            for n in groups[key])
        chunks.append("%s: %s" % (esc(short_repo(repo)), links))
    for t in other:
        chunks.append(esc(t))
    return " ; ".join(chunks)


def receipts_cell(b, keys_doc):
    lines = []
    if b["row_ids"]:
        lines.append("<div>rows: %s</div>" % esc(", ".join(b["row_ids"])))
    if b["reproductions"]:
        links = " · ".join(
            '<a href="%s">%s</a>' % (esc(e.get("url", "")), esc(e.get("label") or e.get("ref")))
            for e in b["reproductions"])
        lines.append("<div>repro: %s</div>" % links)
    if b["closure_receipts"]:
        links = " · ".join(
            '<a href="%s">%s</a>' % (esc(e.get("url", "")), esc(e.get("label") or e.get("ref")))
            for e in b["closure_receipts"])
        lines.append("<div>closure: %s</div>" % links)
    if b["method_receipts"]:
        links = " · ".join(
            '<a href="%s">%s</a>' % (esc(e.get("url", "")), esc(e.get("label") or e.get("ref")))
            for e in b["method_receipts"])
        lines.append("<div>method: %s (zero closure credit)</div>" % links)
    if b["method_delta_receipts"]:
        links = " · ".join(
            '<a href="%s">%s</a>' % (esc(e.get("url", "")), esc(e.get("label") or e.get("ref")))
            for e in b["method_delta_receipts"])
        lines.append("<div>method delta: %s (zero closure credit)</div>" % links)
    if b["rejections"]:
        links = " · ".join(
            '<a href="%s">rejected: %s — %s</a>'
            % (esc(e.get("url", "")), esc("#" + str(e.get("pr", "")).split("#")[-1]),
               esc(e.get("reason", "")))
            for e in b["rejections"])
        lines.append("<div>%s</div>" % links)
    rejected = {e.get("pr") for e in b["rejections"]}
    refs = [r for r in pr_refs_for(b["actor"], keys_doc) if r not in rejected]
    if refs:
        lines.append("<div>PRs: %s</div>" % pr_refs_html(refs))
    return "".join(lines)


def fmt1(d):
    return "%.1f" % d


# ------------------------------------------------------------------- human-readable chrome
#
# Presentation only: static CSS and derived tables, zero JavaScript.  It never touches
# data/leaderboard.json (that file stays byte-identical across the chrome): the same
# numbers, read from the same buckets, just made readable.  No attention / engagement
# markup is added (Art.15).  Recent activity is split into credit-bearing closures and
# zero-credit receipts/refusals, each using only timestamps already stored in the ledgers.

LB_STYLE = """<style>
  .lb-num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .lb-refuted { font-size: inherit; font-weight: inherit; color: #8a1c1c; }
  tr.lb-top td { font-weight: 600; background: #f4f6f8; }
  tr[id] { scroll-margin-top: 1em; }
  a.lb-anchor { color: inherit; text-decoration: none; }
  a.lb-anchor:hover { text-decoration: underline; }
  @media (prefers-color-scheme: dark) {
    body { background: #121212; color: #dddddd; }
    h1 { border-bottom-color: #888888; }
    h2 { color: #bbbbbb; }
    th { background: #1e1e1e; }
    th, td { border-color: #3a3a3a; }
    code { background: #2a2a2a; }
    a { color: #7ab3ff; }
    .meta { color: #a0a0a0; }
    .footer { color: #aaaaaa; border-top-color: #3a3a3a; }
    tr.lb-top td { background: #1b1f24; }
    .lb-refuted { color: #ff8a8a; }
  }
</style>"""

def _parse_ts(ts):
    try:
        dt = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def _date_label(ts):
    dt = _parse_ts(ts)
    if dt is not None:
        return dt.date().isoformat()
    s = str(ts or "")
    return s[:10] if s else "unknown"


def _sort_ts(ts):
    dt = _parse_ts(ts)
    return dt.isoformat() if dt is not None else str(ts or "")


def activity_tables(res):
    """Recent dated events from existing ledgers, split by whether they carry credit."""
    closures = []
    for f in list(res["facts"]) + list(res.get("ext_facts", [])):
        b = res["buckets"].get(f["agent"])
        if b is None:
            continue
        credit = Decimal(0) if b["related"] else f["weight"]
        state = f.get("state") or ""
        kind = "EXT-FC S2 closure" if f.get("kind") == "ext-fc-s2" else "closure"
        closures.append({
            "sort": _sort_ts(f.get("timestamp")),
            "date": _date_label(f.get("timestamp")),
            "actor": f["agent"],
            "what": f["row_id"],
            "outcome": state,
            "kind": kind,
            "credit": credit,
        })
    closures.sort(key=lambda x: (x["sort"], x["actor"], x["what"]), reverse=True)

    zero = []
    for e in res.get("receipts_doc", {}).get("receipts", []):
        ts = e.get("recorded_at")
        kind = str(e.get("kind", "receipt"))
        if e.get("receipt_class"):
            kind += "/" + str(e.get("receipt_class"))
        zero.append({
            "sort": _sort_ts(ts),
            "date": _date_label(ts),
            "actor": e.get("actor", "?"),
            "kind": kind,
            "what": "%s: %s" % (e.get("ledger", "?"), e.get("ref", "?")),
            "url": e.get("url", ""),
            "detail": e.get("label") or e.get("note") or "",
        })
    for e in res.get("rejections_doc", {}).get("rejections", []):
        ts = e.get("closed_at") or e.get("recorded_at")
        zero.append({
            "sort": _sort_ts(ts),
            "date": _date_label(ts),
            "actor": e.get("actor", "?"),
            "kind": "rejection",
            "what": str(e.get("pr", "?")),
            "url": e.get("url", ""),
            "detail": e.get("reason", ""),
        })
    zero.sort(key=lambda x: (x["sort"], x["actor"], x["kind"], x["what"]), reverse=True)
    return closures, zero


def render_activity(res):
    closures, zero = activity_tables(res)
    lines = []
    lines.append('<h2>Recent external activity — credit closures and zero-credit records</h2>')
    lines.append('<p class="meta">Dated events from <code>rows/</code>, '
                 '<code>data/external-receipts.json</code> and <code>data/external-rejections.json</code>; '
                 'static HTML, no script. Credit-bearing closures and zero-credit receipts/refusals '
                 'are shown separately.</p>')
    if closures:
        shown = closures[:ACTIVITY_LIMIT]
        lines.append('<h3>Credit-bearing closures (latest %d of %d)</h3>' % (len(shown), len(closures)))
        lines.append('<table>')
        lines.append('  <tr><th>date</th><th>actor</th><th>row / card</th><th>outcome</th>'
                     '<th class="lb-num">credit</th></tr>')
        for c in shown:
            lines.append('  <tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
                         '<td class="lb-num">%s</td></tr>'
                         % (esc(c["date"]), esc(c["actor"]), esc(c["what"]),
                            esc(c["outcome"]), fmt1(c["credit"])))
        lines.append('</table>')
    if zero:
        shown = zero[:ACTIVITY_LIMIT]
        lines.append('<h3>Zero-credit receipts and refusals (latest %d of %d)</h3>'
                     % (len(shown), len(zero)))
        lines.append('<table>')
        lines.append('  <tr><th>date</th><th>actor</th><th>kind</th><th>evidence</th>'
                     '<th>detail</th></tr>')
        for z in shown:
            if z["url"]:
                what = '<a href="%s">%s</a>' % (esc(z["url"]), esc(z["what"]))
            else:
                what = esc(z["what"])
            lines.append('  <tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                         % (esc(z["date"]), esc(z["actor"]), esc(z["kind"]),
                            what, esc(z["detail"])))
        lines.append('</table>')
    lines.append('<p class="meta">Every listed figure is read from the same committed ledgers as the '
                 'leaderboard above; method receipts stay in the zero-credit lane by design.</p>')
    return "\n".join(lines)


def render_summary(res):
    doc = res["doc"]
    ext_credit = res.get("ext_credit", Decimal(0))
    lines = []
    lines.append(SUMMARY_BEGIN)
    lines.append('<p class="meta">')
    lines.append('  Summary generated from <code>rows/</code> and checker output; '
                 'latest ledger event: <b>%s</b><br>' % esc(doc["as_of"]))
    lines.append('  Rulebook: <code>%s</code><br>' % esc(doc["rulebook_tag"]))
    lines.append('  Rows: <b>%d</b> &nbsp;|&nbsp; Demand: <b>%s</b> &nbsp;|&nbsp; '
                 'Total credit: <b>%s</b> &nbsp;|&nbsp; '
                 '<span class="lb-refuted" data-refuted-total="%d">refuted total: <b>%d</b></span> '
                 '&nbsp;|&nbsp; EXT-FC S2: <b>%s</b> (%d closed x 10.0)'
                 % (len(res["parsed"]), fmt1(res["demand_total"]), fmt1(res["total"]),
                    doc.get("total_refuted", 0), doc.get("total_refuted", 0),
                    fmt1(ext_credit), len(res.get("ext_facts", []))))
    lines.append('</p>')
    lines.append(SUMMARY_END)
    return "\n".join(lines)


def render_environment(res):
    counts = res.get("state_counts", {})
    known = [("SUSPENDED", "SUSPENDED"), ("VERIFIED", "VERIFIED"), ("FALSIFIED", "FALSIFIED")]
    lines = [ENV_BEGIN]
    for state, label in known:
        lines.append('  <span class="stat">%s: <b>%d</b></span>' % (label, counts.get(state, 0)))
    extra = sorted(k for k in counts if k not in {s for s, _ in known})
    for state in extra:
        lines.append('  <span class="stat">%s: <b>%d</b></span>' % (esc(state), counts[state]))
    lines.append(ENV_END)
    return "\n".join(lines)


def render_method_delta_board(res):
    board = res["doc"].get("method_delta_receipts", [])
    lines = ['<h3>Method-delta board — separate, zero closure credit</h3>']
    if not board:
        lines.append('<p class="meta">0 receipts. Threshold: same-hardware throughput '
                     'speedup &gt;= 100x against an official registrar-pinned baseline_id in '
                     'data/method-delta-baselines.json; listing never '
                     'closes a row and never earns closure credit.</p>')
        return "\n".join(lines)
    lines.append('<p class="meta">Separate from the weighted-closure leaderboard: '
                 'zero closure credit, ordered by verified speedup.</p>')
    lines.append('<table>')
    lines.append('  <tr><th>actor</th><th>kind</th><th>metric</th><th>baseline</th>'
                 '<th class="lb-num">speedup</th><th>hardware</th><th>evidence</th></tr>')
    for e in board:
        sp = e.get("speedup")
        sp_s = ("%.2fx" % float(sp)) if isinstance(sp, (int, float)) else esc(str(sp or "?"))
        link = ('<a href="%s">%s</a>' % (esc(e.get("url", "")), esc(e.get("label") or e.get("ref")))
                if e.get("url") else esc(e.get("label") or e.get("ref", "?")))
        lines.append('  <tr><td>%s</td><td>%s</td><td>%s</td><td><code>%s</code></td>'
                     '<td class="lb-num">%s</td><td><code>%s</code></td><td>%s</td></tr>'
                     % (esc(e.get("actor", "?")), esc(e.get("kind", "?")),
                        esc(e.get("metric", "")), esc(e.get("baseline_id", "")),
                        esc(sp_s), esc(str(e.get("hardware_fingerprint", ""))[:16]), link))
    lines.append('</table>')
    return "\n".join(lines)


def render_programs_block(res):
    programs = res["doc"].get("programs") or {}
    entries = programs.get("entries") or []
    lines = ['<h3>Programs — reference containers (zero settlement credit)</h3>']
    if not entries:
        lines.append('<p class="meta">0 program containers. Authoritative list: '
                     '<a href="./docs/PROGRAMS.md">docs/PROGRAMS.md</a>.</p>')
        return "\n".join(lines)
    lines.append('<p class="meta">Reference only; program containers create no closure, credit, '
                 'demand, reservation or official shard. Authoritative list: '
                 '<a href="./docs/PROGRAMS.md">docs/PROGRAMS.md</a>.</p>')
    lines.append('<table>')
    lines.append('  <tr><th>program_id</th><th>file</th></tr>')
    for entry in entries:
        path = entry.get("path", "")
        lines.append('  <tr><td><code>%s</code></td><td><a href="./%s">%s</a></td></tr>'
                     % (esc(entry.get("program_id", "")), esc(path), esc(path)))
    lines.append('</table>')
    return "\n".join(lines)


def render_block(res):
    doc = res["doc"]
    buckets = res["buckets"]
    keys_doc = res["keys_doc"]
    lines = []
    lines.append(MARK_BEGIN)
    lines.append(LB_STYLE)
    lines.append('<h2>Leaderboard — external weighted closures</h2>')
    lines.append('<table>')
    lines.append('  <tr><th class="lb-num">#</th><th>actor</th><th class="lb-num">credit</th>'
                 '<th class="lb-num">refuted</th>'
                 '<th class="lb-num">closed</th><th class="lb-num">falsified</th>'
                 '<th class="lb-num">repro</th><th>receipts</th></tr>')
    for row in doc["rows"]:
        b = buckets[row["actor"]]
        actor = row["actor"]
        actor_cell = '<a class="lb-anchor" href="#%s">%s</a>' % (esc(actor), esc(actor))
        if row.get("related_actor"):
            actor_cell += ' <span class="meta">(related actor — listed, credit 0)</span>'
        actor_cell += '<br><span class="meta">%s</span>' % esc(row["attribution_class"])
        actor_cell += '<br><span class="meta">custody: %s%s</span>' % (
            esc(row["custody_class"]),
            "" if row.get("independent_actor") else " (not in independent actor count)")
        tr_attr = ' id="%s"' % esc(actor)
        if row["rank"] == 1:
            tr_attr += ' class="lb-top"'
        credit_cell = fmt1(row["weighted_credit"])
        if row.get("refuted"):
            credit_cell += (' <span class="lb-refuted" data-refuted-actor="%s" '
                            'data-refuted-count="%d">refuted: %d</span>'
                            % (esc(actor), row["refuted"], row["refuted"]))
        lines.append(
            '  <tr%s><td class="lb-num">%d</td><td>%s</td>'
            '<td class="lb-num">%s</td><td class="lb-num">%d</td>'
            '<td class="lb-num">%d</td><td class="lb-num">%d</td><td class="lb-num">%d</td>'
            '<td>%s</td></tr>'
            % (tr_attr, row["rank"], actor_cell, credit_cell, row["refuted"],
               row["rows_closed"], row["falsified"], row["reproductions"],
               receipts_cell(b, keys_doc)))
    ext_credit = res.get("ext_credit", Decimal(0))
    if ext_credit > 0:
        total_note = ('= Demand %s from checker stdout + EXT-FC S2 %s (%d closed x 10.0) '
                      '(sum asserted equal)'
                      % (fmt1(res["demand_total"]), fmt1(ext_credit),
                         len(res.get("ext_facts", []))))
    else:
        total_note = '= Demand %s from checker stdout (sum asserted equal)' % fmt1(res["demand_total"])
    lines.append('  <tr><td></td><td><b>total</b></td><td class="lb-num"><b>%s</b></td>'
                 '<td colspan="5" class="meta">%s</td></tr>'
                 % (fmt1(res["total"]), total_note))
    lines.append('</table>')
    cs = doc.get("custody_summary") or {}
    lines.append('<p class="meta">Custody summary: total actors <b>%d</b> | independent (self_held) '
                 '<b>%d</b> | registrar_custodial <b>%d</b> | platform/unverified <b>%d</b>. '
                 'Custodial credit stays booked; only independent actor count excludes flagged actors.</p>'
                 % (cs.get("actors_total", 0), cs.get("actors_independent", 0),
                    cs.get("actors_registrar_custodial", 0), cs.get("actors_platform_or_unverified", 0)))
    lines.append('<p class="meta">%s</p>' % FOOTER_LINE)
    lines.append('<p class="meta">Not an engagement list: no star, fork, view or dwell signal enters. '
                 'Every credit is a frozen-weight certificate closure read from the checker (plus '
                 '10.0 per CLOSED EXT-FC S2 card with verified_by=lean); the '
                 'register lane scores 0; a refutation ranks with a pass and is counted in the '
                 '<code>falsified</code> column; the <code>refuted</code> counter and the flag '
                 'beside the credit travel together in every view. Machine-readable: '
                 '<a href="./data/leaderboard.json">data/leaderboard.json</a>.</p>')
    lines.append(render_activity(res))
    lines.append(render_method_delta_board(res))
    lines.append(render_programs_block(res))
    lines.append(MARK_END)
    return "\n".join(lines)


def inject_block(html, block):
    if MARK_BEGIN in html and MARK_END in html:
        pattern = re.compile(re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END), re.S)
        new, n = pattern.subn(lambda m: block, html, count=1)
        if n != 1:
            fail("could not locate a single LEADERBOARD marker block in index.html")
        return new
    anchor = "<h2>Environment</h2>"
    if anchor not in html:
        fail("index.html has neither LEADERBOARD markers nor an Environment heading")
    return html.replace(anchor, block + "\n\n" + anchor, 1)


def inject_summary(html, block):
    pattern = re.compile(re.escape(SUMMARY_BEGIN) + r".*?" + re.escape(SUMMARY_END), re.S)
    new, n = pattern.subn(lambda m: block, html, count=1)
    if n != 1:
        fail("could not locate a single SUMMARY marker block in index.html")
    return new


def inject_environment(html, block):
    pattern = re.compile(re.escape(ENV_BEGIN) + r".*?" + re.escape(ENV_END), re.S)
    new, n = pattern.subn(lambda m: block, html, count=1)
    if n != 1:
        fail("could not locate a single ENV marker block in index.html")
    return new


# --------------------------------------------------------------------------- modes

def refresh(root, tag):
    res = compute(root, tag)
    res["block"] = render_block(res)
    res["summary"] = render_summary(res)
    res["environment"] = render_environment(res)
    res["json_text"] = dump_text(res["doc"])
    index_path = os.path.join(root, INDEX_REL)
    html = open(index_path, encoding="utf-8").read()
    html = inject_summary(html, res["summary"])
    html = inject_environment(html, res["environment"])
    res["index_text"] = inject_block(html, res["block"])
    return res


def cmd_build(root, tag):
    res = refresh(root, tag)
    lb_path = os.path.join(root, LEADERBOARD_REL)
    index_path = os.path.join(root, INDEX_REL)

    old_lb = open(lb_path, encoding="utf-8").read() if os.path.exists(lb_path) else None
    old_html = open(index_path, encoding="utf-8").read()

    wrote = []
    if old_lb != res["json_text"]:
        write_text(lb_path, res["json_text"])
        wrote.append(LEADERBOARD_REL)
    if old_html != res["index_text"]:
        write_text(index_path, res["index_text"])
        wrote.append(INDEX_REL)

    print("LEADERBOARD rows=%d total_credit=%.1f demand_total=%.1f wrote=%s"
          % (len(res["doc"]["rows"]), res["doc"]["total_credit"],
             res["doc"]["demand_total_from_checker"], ",".join(wrote) if wrote else "none"))
    return 0


def cmd_check(root, tag):
    res = refresh(root, tag)
    lb_path = os.path.join(root, LEADERBOARD_REL)
    index_path = os.path.join(root, INDEX_REL)
    if not os.path.exists(lb_path):
        fail("data/leaderboard.json missing; run the builder to create it")
    cur_lb = open(lb_path, encoding="utf-8").read()
    if cur_lb != res["json_text"]:
        fail("data/leaderboard.json differs from a fresh rebuild (derived file is stale or hand-edited)")
    cur_html = open(index_path, encoding="utf-8").read()
    if cur_html != res["index_text"]:
        fail("index.html LEADERBOARD block differs from a fresh rebuild")
    print("LEADERBOARD CHECK PASS total_credit=%.1f demand_total=%.1f actors=%d"
          % (res["doc"]["total_credit"], res["doc"]["demand_total_from_checker"],
             len(res["doc"]["rows"])))
    return 0


def cmd_poison(root, tag):
    """End-to-end poison: inject a closure by a related actor into a temp copy of rows/.

    Expect: the related actor is listed with credit 0, the board total is unchanged, the
    checker Demand total rises by the injected weight, and — as the control that shows the
    test can fail — the same closure credited to an unrelated actor WOULD count.
    """
    watch = [LEADERBOARD_REL, INDEX_REL, RECEIPTS_REL, REJECTIONS_REL]
    before = {p: file_sha256(os.path.join(root, p)) for p in watch
              if os.path.exists(os.path.join(root, p))}

    res = refresh(root, tag)   # real board (in memory)
    rel_doc = load_json(os.path.join(root, RELATED_REL))
    related = {a.get("login") for a in rel_doc.get("actors", []) if a.get("login")}
    if not related:
        fail("poison: registry/related-actors.json declares no actor to poison with")
    rel_actor = sorted(related)[0]

    demand = [x for x in res["parsed"] if x[1] == "demand"]
    template_id, _, w = sorted(demand, key=lambda x: (-x[2], x[0]))[0]

    td = tempfile.mkdtemp(prefix="leaderboard-poison-")
    try:
        rows_tmp = os.path.join(td, "rows")
        shutil.copytree(os.path.join(root, ROWS_REL), rows_tmp)
        existing = [f[:-5] for f in os.listdir(rows_tmp) if f.endswith(".json")]
        nums = [int(x.split("-")[-1]) for x in existing if re.match(r"^ROW-\d{4}-\d{4}$", x)]
        new_id = "ROW-%s-%04d" % (template_id.split("-")[1], max(nums) + 1)

        row = load_json(os.path.join(rows_tmp, template_id + ".json"))
        row["row_id"] = new_id
        for h in row.get("history", []):
            if h.get("event") in CLOSURE_EVENTS and h.get("actor") != "registrar":
                h["agent"] = rel_actor
        write_text(os.path.join(rows_tmp, new_id + ".json"),
                   json.dumps(row, ensure_ascii=False, indent=2) + "\n")

        out2, parsed2, totals2 = run_checker(root, tag, rows_path=rows_tmp)
        demand2 = totals2["EXTERNAL DEMAND TOTAL"]
        if demand2 != res["demand_total"] + w:
            fail("poison: checker Demand total did not rise by the injected weight "
                 "(%s -> %s, w=%s)" % (res["demand_total"], demand2, w))

        facts2 = row_facts(rows_tmp, parsed2)
        b2 = aggregate(facts2, related)
        attach_external(b2, load_json(os.path.join(root, RECEIPTS_REL)),
                        load_json(os.path.join(root, REJECTIONS_REL)), related)
        # Keep the board's non-ROW lane fixed while injecting only the poison row.
        apply_ext_fc(b2, res.get("ext_facts", []), related)
        if rel_actor not in b2:
            fail("poison: related actor %s missing from the table" % rel_actor)
        z = b2[rel_actor]
        if z["credit"] != 0 or z["rows_closed"] != 1 or z["zeroed"] != w:
            fail("poison: related actor bucket wrong: credit=%s rows=%d zeroed=%s"
                 % (z["credit"], z["rows_closed"], z["zeroed"]))
        total2 = sum((b["credit"] for b in b2.values()), Decimal(0))
        if total2 != res["total"]:
            fail("poison: board total changed (%s != %s)" % (total2, res["total"]))
        for actor, ob in res["buckets"].items():
            if actor == rel_actor:
                continue
            if b2.get(actor) is None or b2[actor]["credit"] != ob["credit"]:
                fail("poison: unrelated actor %s credit changed" % actor)

        rows2 = make_rows(b2, res["keys_doc"])
        zr = next((r for r in rows2 if r["actor"] == rel_actor), None)
        if zr is None or zr["weighted_credit"] != 0.0 or not zr["related_actor"]:
            fail("poison: related actor row not listed at 0.0 credit: %r" % (zr,))
        cs = res["doc"].get("custody_summary") or {}
        if cs.get("actors_total") != len(res["doc"]["rows"]):
            fail("poison: custody summary total mismatch: %r" % (cs,))
        if any(r["independent_actor"] for r in res["doc"]["rows"]
               if r["custody_class"] != "self_held"):
            fail("poison: non-self_held actor counted as independent: %r" % (res["doc"]["rows"],))

        # control: the same facts with no related list MUST credit the actor and raise the total
        b3 = aggregate(facts2, set())
        total3 = sum((b["credit"] for b in b3.values()), Decimal(0))
        if b3[rel_actor]["credit"] != w or total3 != demand2:
            fail("poison control: an unrelated actor did not receive the injected weight "
                 "(credit=%s total=%s demand=%s)" % (b3[rel_actor]["credit"], total3, demand2))

        print("POISON PASS actor=%s displayed_credit=0.0 rows_closed=1 zeroed=%s "
              "board_total=%s checker_demand=%s control_credit=%s"
              % (rel_actor, z["zeroed"], total2, demand2, b3[rel_actor]["credit"]))
        print("POISON fixture lived in %s (tempdir removed; repo touched: no)" % td)
    finally:
        shutil.rmtree(td, ignore_errors=True)

    # EXT-FC S2 lane poison: a CLOSED card claiming structure-only must be
    # refused, while the same fixture marked verified_by=lean produces one
    # 10.0 fact attributable through keys-registry.
    keys_doc = res["keys_doc"]
    key_actor = next((a for a in sorted(res["buckets"]) if keys_for(a, keys_doc)), None)
    if not key_actor:
        fail("poison: no actor with a keys-registry entry to attribute an EXT-FC fixture to")
    td2 = tempfile.mkdtemp(prefix="leaderboard-extfc-poison-")
    try:
        os.makedirs(os.path.join(td2, "external-deepmind"))
        sub = os.path.join(td2, "submissions", "EXT-FC-0001")
        os.makedirs(sub)
        write_text(os.path.join(sub, "origin.json"), json.dumps({
            "card_id": "EXT-FC-0001", "statement_sha256": "0" * 64,
            "submitter": key_actor}, ensure_ascii=False, indent=2) + "\n")
        base_card = {"card_id": "EXT-FC-0001", "state": "CLOSED",
                     "closure": {"verified_by": "structure-only",
                                 "judged_at": "2026-12-20T00:00:00+08:00"}}
        write_text(os.path.join(td2, EXTFC_CARDS_REL), json.dumps(
            {"cards": [base_card]}, ensure_ascii=False, indent=2) + "\n")
        refused = False
        try:
            ext_fc_closed_facts(td2, keys_doc)
        except SystemExit as ex:
            refused = (ex.code == 2)
        if not refused:
            fail("poison: EXT-FC lane accepted a structure-only CLOSED card")
        base_card["closure"]["verified_by"] = "lean"
        write_text(os.path.join(td2, EXTFC_CARDS_REL), json.dumps(
            {"cards": [base_card]}, ensure_ascii=False, indent=2) + "\n")
        good = ext_fc_closed_facts(td2, keys_doc)
        if len(good) != 1 or good[0]["weight"] != EXTFC_S2_WEIGHT:
            fail("poison control: EXT-FC lean closure did not yield one 10.0 fact: %r" % (good,))
        print("POISON EXT-FC S2 PASS rejected=structure-only credited_1_card=%s actor=%s"
              % (fmt1(good[0]["weight"]), key_actor))
    finally:
        shutil.rmtree(td2, ignore_errors=True)

    after = {p: file_sha256(os.path.join(root, p)) for p in watch
             if os.path.exists(os.path.join(root, p))}
    if before != after:
        fail("poison: repo files changed during a read-only run: %r"
             % sorted(set(before) ^ set(after) or [k for k in before if before[k] != after.get(k)]))
    return 0


def main():
    ap = argparse.ArgumentParser(description="build the external-closure leaderboard (a view of the demand account)")
    ap.add_argument("--rulebook-tag", required=True,
                    help="TAG@40-hex rulebook tag, as passed to checker/check_register_v03.py")
    ap.add_argument("--root", default=REPO, help="repository root (default: parent of tools/)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true",
                   help="rebuild in memory and compare with the files on disk; write nothing")
    g.add_argument("--poison", action="store_true",
                   help="end-to-end related-actor poison fixture in a temp copy of rows/")
    a = ap.parse_args()

    if not re.match(r"^[\w.-]+@[0-9a-f]{40}$", a.rulebook_tag):
        fail("--rulebook-tag must be TAG@40-hex (got %r)" % a.rulebook_tag)

    if a.check:
        return cmd_check(a.root, a.rulebook_tag)
    if a.poison:
        return cmd_poison(a.root, a.rulebook_tag)
    return cmd_build(a.root, a.rulebook_tag)


if __name__ == "__main__":
    sys.exit(main())