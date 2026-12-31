#!/usr/bin/env python3
"""Build data/proof-award-ledger.json — dated decomposition of proof-board credits.

The proof board is derived from four dated sources already in the repository:
  * math closure rows from checker demand output + rows/ROW-*.json history;
  * CLOSED EXT-FC-S2 cards (external-deepmind/cards.json + submissions/.../origin.json);
  * cross-ledger closures (data/global-credit-ledger.json closure_entries);
  * T2 draft credits (data/t2-credit-ledger.json + data/t2-credit-dates.json).

This script does not change any raw settlement credit.  It materializes one
dated award row per credit so tools/five_board_recognition.py can apply the
award-date capability factor uniformly to every actor on the proof board.
Five-board validation enforces that raw weights reconcile actor-by-actor with
data/leaderboard.json (total_closure_credit + t2_credit).

Usage:
  python tools/build_proof_award_ledger.py --root . --write
  python tools/build_proof_award_ledger.py --root . --check
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import build_leaderboard as bl  # noqa: E402

REL = "data/proof-award-ledger.json"
SCHEMA = "aml-proof-award-ledger/v1"


def fail(msg: str) -> None:
    raise SystemExit("REFUSED: " + msg)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def date_part(value: str, label: str) -> str:
    if not isinstance(value, str) or len(value) < 10:
        fail(f"missing/invalid date for {label}: {value!r}")
    return value[:10]


def build(root: Path) -> dict:
    lb = load_json(root / "data/leaderboard.json")
    tag = lb.get("rulebook_tag")
    if not tag:
        fail("data/leaderboard.json missing rulebook_tag")
    _out, parsed, _totals = bl.run_checker(str(root), tag)
    facts = bl.row_facts(str(root / "rows"), parsed)
    keys_doc = load_json(root / "data/keys-registry.json")
    ext_facts = bl.ext_fc_closed_facts(str(root), keys_doc)
    global_doc = load_json(root / "data/global-credit-ledger.json")
    cross_entries = global_doc.get("closure_entries", [])
    t2_entries = load_json(root / "data/t2-credit-ledger.json").get("entries", [])
    t2_dates = load_json(root / "data/t2-credit-dates.json").get("entries", [])
    date_by_id = {e["entry_id"]: e for e in t2_dates}

    entries: list[dict] = []
    for f in facts:
        if f.get("refuted"):
            continue
        entries.append({
            "entry_id": f"math:{f['row_id']}",
            "actor": f["agent"],
            "kind": "math_closure",
            "weight": float(Decimal(str(f["weight"]))),
            "date": date_part(f.get("timestamp"), f["row_id"]),
            "ref": f["row_id"],
        })
    for f in ext_facts:
        entries.append({
            "entry_id": f"extfc:{f['row_id']}",
            "actor": f["agent"],
            "kind": "ext_fc_s2",
            "weight": float(Decimal(str(f["weight"]))),
            "date": date_part(f.get("timestamp"), f["row_id"]),
            "ref": f["row_id"],
        })
    for e in cross_entries:
        entries.append({
            "entry_id": f"cross:{e['id']}",
            "actor": e["actor"],
            "kind": "cross_closure",
            "weight": float(Decimal(str(e["weight"]))),
            "date": date_part(e.get("closed_at"), e["id"]),
            "ref": e.get("row_id") or e["id"],
        })
    for e in t2_entries:
        did = e["entry_id"]
        if did not in date_by_id:
            fail(f"T2 entry missing date: {did}")
        entries.append({
            "entry_id": did,
            "actor": e["actor"],
            "kind": "t2_credit",
            "weight": float(Decimal(str(e["weight"]))),
            "date": date_part(date_by_id[did].get("recorded_at"), did),
            "ref": e.get("action_id") or did,
        })

    seen: set[str] = set()
    for e in entries:
        if e["entry_id"] in seen:
            fail(f"duplicate proof award entry_id {e['entry_id']}")
        seen.add(e["entry_id"])

    # Reconcile raw totals actor-by-actor with leaderboard proof totals.
    raw: dict[str, Decimal] = {}
    for e in entries:
        raw[e["actor"]] = raw.get(e["actor"], Decimal(0)) + Decimal(str(e["weight"]))
    want: dict[str, Decimal] = {}
    for row in lb.get("rows", []):
        c = Decimal(str(row.get("total_closure_credit", 0))) + Decimal(str(row.get("t2_credit", 0)))
        if c:
            want[row["actor"]] = c
    if raw != want:
        fail(f"proof raw totals mismatch leaderboard: got={raw} want={want}")

    entries.sort(key=lambda x: (x["date"], x["entry_id"]))
    doc = {
        "schema": SCHEMA,
        "status": "ACTIVE",
        "rule": (
            "Derived dated decomposition of proof-board credits from math closure rows, "
            "EXT-FC-S2 closed cards, cross-ledger closures, and T2 draft credits. "
            "Raw weights reconcile actor-by-actor with data/leaderboard.json "
            "(total_closure_credit + t2_credit). Used only by the five-board recognition "
            "layer to apply the award-date capability factor uniformly to all actors."
        ),
        "entries": entries,
    }
    return doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build/check dated proof award ledger")
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    doc = build(root)
    out = root / REL
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"WROTE {REL}: {len(doc['entries'])} entries")
        return 0
    if args.check:
        if not out.is_file() or out.read_text(encoding="utf-8") != text:
            fail(f"{REL} is stale or modified; run --write")
        print(f"PASS proof-award-ledger: {len(doc['entries'])} entries")
        return 0
    print(f"proof-award-ledger: {len(doc['entries'])} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
