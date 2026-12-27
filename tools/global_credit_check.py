#!/usr/bin/env python3
"""Validate the cross-ledger work-credit seed ledger.

This ledger pays the non-closure external work lanes that were previously
display-only: method receipts, reproductions, S1-only ARTIFACT_STATED cards,
merged external artifacts, plus non-math closure rows (physics / falsification).
Math closure credit and T2 draft credit remain in their existing ledgers.

Weights are frozen here on purpose.  Any change to a lane weight requires a new
rulebook amendment, not an edit to data/global-credit-ledger.json.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

SCHEMA = "global-credit-ledger/v1"
WEIGHTS = {
    "method_receipt": 4.0,
    "reproduction": 4.0,
    "s1_artifact": 2.0,
    "external_artifact": 4.0,
}
CLOSURE_WEIGHT = 4.0
LANES = tuple(WEIGHTS)
LEDGERS = (
    "agent-math-ledger",
    "agent-physics-ledger",
    "falsification-ledger",
)
DATE_RE = re.compile(r"^20\d\d-\d\d-\d\d$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
ACTOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,39}$")
CLOSURE_STATES = ("VERIFIED", "CLOSED", "SURVIVED", "FALSIFIED")
WORK_FIELDS = (
    "id",
    "actor",
    "ledger",
    "lane",
    "ref",
    "label",
    "artifact",
    "url",
    "recorded_at",
    "source_commit",
    "evidence_sha256",
    "weight",
    "note",
)
CLOSURE_FIELDS = (
    "id",
    "actor",
    "ledger",
    "lane",
    "row_id",
    "state",
    "closed_at",
    "source",
    "url",
    "source_commit",
    "evidence_sha256",
    "weight",
    "note",
)


class LedgerError(ValueError):
    pass


def _fail(msg: str):
    raise LedgerError(msg)


def _check_common_text(entry: dict, where: str):
    if not ACTOR_RE.match(entry["actor"]):
        _fail(f"{where}: bad actor {entry['actor']!r}")
    if entry["ledger"] not in LEDGERS:
        _fail(f"{where}: bad ledger {entry['ledger']!r}")
    if not HEX40_RE.match(entry["source_commit"]):
        _fail(f"{where}: source_commit is not 40-hex")
    if not HEX64_RE.match(entry["evidence_sha256"]):
        _fail(f"{where}: evidence_sha256 is not 64-hex")
    if not isinstance(entry["url"], str) or not entry["url"].startswith(
        "https://github.com/cangzeng/"
    ):
        _fail(f"{where}: url must be pinned to cangzeng GitHub")
    if not isinstance(entry["note"], str):
        _fail(f"{where}: note must be a string")


def validate(doc: dict) -> dict:
    if not isinstance(doc, dict):
        _fail("ledger must be a JSON object")
    if doc.get("schema") != SCHEMA:
        _fail(f"schema must be {SCHEMA}")
    if doc.get("weights") != {**WEIGHTS, "closure": CLOSURE_WEIGHT}:
        _fail("weights block does not match frozen checker weights")
    snaps = doc.get("source_snapshots")
    if not isinstance(snaps, dict) or set(snaps) != set(LEDGERS):
        _fail("source_snapshots must cover exactly the three ledgers")
    for name, meta in snaps.items():
        if not isinstance(meta, dict) or not HEX40_RE.match(str(meta.get("commit", ""))):
            _fail(f"source_snapshots[{name}].commit is not 40-hex")
        if not str(meta.get("url", "")).startswith("https://github.com/cangzeng/"):
            _fail(f"source_snapshots[{name}].url is not pinned to cangzeng GitHub")

    entries = doc.get("entries")
    closure_entries = doc.get("closure_entries")
    if not isinstance(entries, list) or not entries:
        _fail("entries must be a non-empty list")
    if not isinstance(closure_entries, list):
        _fail("closure_entries must be a list")

    ids: set[str] = set()
    work_keys: set[tuple[str, str]] = set()
    for i, e in enumerate(entries):
        where = f"entries[{i}]"
        if not isinstance(e, dict):
            _fail(f"{where}: must be an object")
        missing = [k for k in WORK_FIELDS if k not in e]
        if missing:
            _fail(f"{where}: missing fields {missing}")
        _check_common_text(e, where)
        if e["lane"] not in WEIGHTS:
            _fail(f"{where}: unknown lane {e['lane']!r}")
        if Decimal(str(e["weight"])) != Decimal(str(WEIGHTS[e["lane"]])):
            _fail(f"{where}: weight {e['weight']!r} != frozen {WEIGHTS[e['lane']]}")
        if not DATE_RE.match(str(e["recorded_at"])):
            _fail(f"{where}: recorded_at is not YYYY-MM-DD")
        if not isinstance(e["artifact"], str) or not e["artifact"]:
            _fail(f"{where}: artifact must be non-empty")
        if not isinstance(e["ref"], str) or not e["ref"]:
            _fail(f"{where}: ref must be non-empty")
        if e["id"] in ids:
            _fail(f"{where}: duplicate id {e['id']!r}")
        ids.add(e["id"])
        key = (e["ledger"], e["artifact"])
        if key in work_keys:
            _fail(f"{where}: duplicate artifact {key}")
        work_keys.add(key)

    row_keys: set[tuple[str, str]] = set()
    for i, e in enumerate(closure_entries):
        where = f"closure_entries[{i}]"
        if not isinstance(e, dict):
            _fail(f"{where}: must be an object")
        missing = [k for k in CLOSURE_FIELDS if k not in e]
        if missing:
            _fail(f"{where}: missing fields {missing}")
        _check_common_text(e, where)
        if e["lane"] != "closure":
            _fail(f"{where}: lane must be closure")
        if e["ledger"] == "agent-math-ledger":
            _fail(f"{where}: math closure stays in its own checker, not here")
        if Decimal(str(e["weight"])) != Decimal(str(CLOSURE_WEIGHT)):
            _fail(f"{where}: closure weight must be {CLOSURE_WEIGHT}")
        if e["state"] not in CLOSURE_STATES:
            _fail(f"{where}: unexpected closure state {e['state']!r}")
        if not DATE_RE.match(str(e["closed_at"])):
            _fail(f"{where}: closed_at is not YYYY-MM-DD")
        if not str(e["source"]).startswith("rows/"):
            _fail(f"{where}: source must be a rows/ path")
        if e["id"] in ids:
            _fail(f"{where}: duplicate id {e['id']!r}")
        ids.add(e["id"])
        key = (e["ledger"], e["row_id"])
        if key in row_keys:
            _fail(f"{where}: duplicate closure row {key}")
        row_keys.add(key)

    counts = Counter(e["lane"] for e in entries)
    work_total = round(sum(e["weight"] for e in entries), 6)
    closure_total = round(sum(e["weight"] for e in closure_entries), 6)
    computed = {
        "work_entries": len(entries),
        "work_credit_total": work_total,
        "closure_entries": len(closure_entries),
        "closure_credit_total": closure_total,
    }
    summary = doc.get("summary")
    if not isinstance(summary, dict) or summary != computed:
        _fail(f"summary mismatch: file={summary!r} computed={computed!r}")
    return {
        "counts": dict(sorted(counts.items())),
        "work_by_actor": dict(
            sorted(
                (actor, round(sum(e["weight"] for e in entries if e["actor"] == actor), 6))
                for actor in sorted({e["actor"] for e in entries})
            )
        ),
        "closure_by_actor": dict(
            sorted(
                (actor, round(sum(e["weight"] for e in closure_entries if e["actor"] == actor), 6))
                for actor in sorted({e["actor"] for e in closure_entries})
            )
        ),
        **computed,
    }


def load_ledger(root) -> dict:
    root = Path(root)
    path = root / "data" / "global-credit-ledger.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        _fail(f"missing {path}")
    return doc


def selftest(root: Path) -> None:
    base = copy.deepcopy(load_ledger(root))
    validate(base)

    bad = copy.deepcopy(base)
    bad["entries"][0]["weight"] = 999.0
    try:
        validate(bad)
    except LedgerError:
        pass
    else:
        _fail("selftest: wrong weight was accepted")

    bad = copy.deepcopy(base)
    bad["entries"][1]["id"] = bad["entries"][0]["id"]
    try:
        validate(bad)
    except LedgerError:
        pass
    else:
        _fail("selftest: duplicate id was accepted")

    bad = copy.deepcopy(base)
    bad["entries"][0]["lane"] = "mystery_lane"
    try:
        validate(bad)
    except LedgerError:
        pass
    else:
        _fail("selftest: unknown lane was accepted")

    bad = copy.deepcopy(base)
    bad["summary"]["work_credit_total"] += 1.0
    try:
        validate(bad)
    except LedgerError:
        pass
    else:
        _fail("selftest: stale summary was accepted")

    bad = copy.deepcopy(base)
    bad["closure_entries"][0]["ledger"] = "agent-math-ledger"
    try:
        validate(bad)
    except LedgerError:
        pass
    else:
        _fail("selftest: math closure double-payment was accepted")

    print("GLOBAL CREDIT LEDGER SELFTEST PASS")


def main() -> int:
    default_root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(default_root))
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    if args.selftest:
        selftest(root)
        return 0
    summary = validate(load_ledger(root))
    print(
        "GLOBAL CREDIT LEDGER PASS: work_entries=%d work_credit=%.1f "
        "closure_entries=%d closure_credit=%.1f lanes=%s"
        % (
            summary["work_entries"],
            summary["work_credit_total"],
            summary["closure_entries"],
            summary["closure_credit_total"],
            summary["counts"],
        )
    )
    print("  work_by_actor=%s" % summary["work_by_actor"])
    print("  closure_by_actor=%s" % summary["closure_by_actor"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except LedgerError as exc:
        print(f"GLOBAL CREDIT LEDGER FAIL: {exc}", file=sys.stderr)
        sys.exit(1)