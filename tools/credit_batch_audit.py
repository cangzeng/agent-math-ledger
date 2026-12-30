#!/usr/bin/env python3
"""Sidecar batch audit of the global credit ledger (PR-D).

Reads data/global-credit-ledger.json and reports, without changing any score,
weight, leaderboard, row, task, feed, or credit file:

  declared_sum          sum of every declared ledger weight
  audited_distinct_gain sum of one gain per shared object (max weight in group)
  overlap               declared_sum - audited_distinct_gain
  shared_objects        object keys claimed by more than one ledger entry

Object keys are intentionally mechanical:
  * work entry:    <ledger>::<artifact>   (fallback: <ledger>::<ref>)
  * closure entry: <ledger>::<source>     (fallback: <ledger>::<row_id>)

A zero overlap reading means no shared object was detected by these keys.
It is NOT a proof that no conceptual overlap exists.  This is an advisory
sidecar only; see the honesty field in data/credit-batch-audit.json.

Run:
  python tools/credit_batch_audit.py --root . --write
  python tools/credit_batch_audit.py --root . --check
  python tools/credit_batch_audit.py --selftest
  python tools/credit_batch_audit.py --poison
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

SCHEMA = "aml-credit-batch-audit/v1"
LEDGER_SCHEMA = "global-credit-ledger/v1"
LEDGER_REL = "data/global-credit-ledger.json"
OUT_REL = "data/credit-batch-audit.json"


class AuditError(ValueError):
    """Malformed ledger input (fail closed)."""


def _dec(value, where):
    if isinstance(value, bool):
        raise AuditError("%s must be numeric, not bool" % where)
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise AuditError("%s must be numeric" % where)
    if not d.is_finite() or d < 0:
        raise AuditError("%s must be a non-negative finite number" % where)
    return d


def _text(entry, key, where):
    v = entry.get(key)
    if not isinstance(v, str) or not v.strip():
        raise AuditError("%s.%s must be a non-empty string" % (where, key))
    return v.strip()


def _canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _record_from_entry(entry, where, closure=False):
    if not isinstance(entry, dict):
        raise AuditError("%s must be an object" % where)
    eid = _text(entry, "id", where)
    ledger = _text(entry, "ledger", where)
    lane = _text(entry, "lane", where)
    actor = _text(entry, "actor", where)
    weight = _dec(entry.get("weight"), where + ".weight")
    if closure:
        source = entry.get("source") or entry.get("row_id")
        if not isinstance(source, str) or not source.strip():
            raise AuditError("%s needs source or row_id" % where)
        obj = source.strip()
    else:
        artifact = entry.get("artifact") or entry.get("ref")
        if not isinstance(artifact, str) or not artifact.strip():
            raise AuditError("%s needs artifact or ref" % where)
        obj = artifact.strip()
    return {
        "id": eid,
        "ledger": ledger,
        "lane": lane,
        "actor": actor,
        "weight": weight,
        "object_key": "%s::%s" % (ledger, obj),
        "object": obj,
        "kind": "closure" if closure else "work",
    }


def audit(doc, source_sha256=None):
    """Return the sidecar audit report for a global-credit-ledger document."""
    if not isinstance(doc, dict):
        raise AuditError("ledger document must be an object")
    if doc.get("schema") != LEDGER_SCHEMA:
        raise AuditError("ledger schema must be %s" % LEDGER_SCHEMA)
    entries = doc.get("entries")
    closures = doc.get("closure_entries")
    if not isinstance(entries, list) or not isinstance(closures, list):
        raise AuditError("entries and closure_entries must be lists")
    records = []
    seen_ids = set()
    for i, entry in enumerate(entries):
        r = _record_from_entry(entry, "entries[%d]" % i, closure=False)
        if r["id"] in seen_ids:
            raise AuditError("duplicate entry id: %s" % r["id"])
        seen_ids.add(r["id"])
        records.append(r)
    for i, entry in enumerate(closures):
        r = _record_from_entry(entry, "closure_entries[%d]" % i, closure=True)
        if r["id"] in seen_ids:
            raise AuditError("duplicate entry id: %s" % r["id"])
        seen_ids.add(r["id"])
        records.append(r)

    groups = {}
    for r in records:
        groups.setdefault(r["object_key"], []).append(r)

    declared_sum = sum((r["weight"] for r in records), Decimal("0"))
    audited_distinct_gain = Decimal("0")
    shared_objects = []
    cross_lane = []
    for key in sorted(groups):
        group = groups[key]
        group_declared = sum((r["weight"] for r in group), Decimal("0"))
        # Conservative distinct gain: count a shared object once, at its
        # highest declared weight.  Non-shared objects keep their weight.
        distinct = max(r["weight"] for r in group)
        audited_distinct_gain += distinct
        if len(group) > 1:
            lanes = sorted({r["lane"] for r in group})
            item = {
                "object_key": key,
                "lanes": lanes,
                "cross_lane": len(lanes) > 1,
                "entry_count": len(group),
                "declared_sum": float(group_declared),
                "distinct_gain": float(distinct),
                "overlap": float(group_declared - distinct),
                "entries": [
                    {
                        "id": r["id"],
                        "actor": r["actor"],
                        "lane": r["lane"],
                        "kind": r["kind"],
                        "weight": float(r["weight"]),
                    }
                    for r in sorted(group, key=lambda x: x["id"])
                ],
            }
            shared_objects.append(item)
            if item["cross_lane"]:
                cross_lane.append(item)

    overlap = declared_sum - audited_distinct_gain
    return {
        "schema": SCHEMA,
        "source": LEDGER_REL,
        "source_schema": doc.get("schema"),
        "source_compiled_on": doc.get("compiled_on"),
        "source_sha256": source_sha256,
        "declared_sum": float(declared_sum),
        "audited_distinct_gain": float(audited_distinct_gain),
        "overlap": float(overlap),
        "shared_objects": shared_objects,
        "cross_lane_shared_objects": cross_lane,
        "counts": {
            "work_entries": len(entries),
            "closure_entries": len(closures),
            "total_entries": len(records),
            "unique_objects": len(groups),
            "shared_objects": len(shared_objects),
            "cross_lane_shared_objects": len(cross_lane),
        },
        "honesty": (
            "Mechanical sidecar audit only. A zero overlap reading means no shared "
            "object was detected under the declared keys; it is not a proof that no "
            "conceptual overlap exists. This report does not change weights, "
            "leaderboards, row states, credit, or any scoring rule."
        ),
    }


def canonical_report_bytes(report):
    return _canonical(report)


def write_report(root):
    root = Path(root)
    ledger_path = root / LEDGER_REL
    raw = ledger_path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    source_sha = hashlib.sha256(raw).hexdigest()
    report = audit(doc, source_sha256=source_sha)
    out = root / OUT_REL
    out.write_bytes(canonical_report_bytes(report))
    return report


def check_report(root):
    root = Path(root)
    ledger_path = root / LEDGER_REL
    out = root / OUT_REL
    if not ledger_path.exists():
        return ["missing %s" % LEDGER_REL]
    if not out.exists():
        return ["missing %s" % OUT_REL]
    raw = ledger_path.read_bytes()
    expected = audit(json.loads(raw.decode("utf-8")),
                     source_sha256=hashlib.sha256(raw).hexdigest())
    actual_text = out.read_text(encoding="utf-8")
    if actual_text != canonical_report_bytes(expected).decode("utf-8"):
        return ["drift: %s does not match regenerated audit" % OUT_REL]
    return []


def _synthetic_entries():
    base = {
        "schema": LEDGER_SCHEMA,
        "compiled_on": "2026-12-31",
        "entries": [
            {"id": "w-1", "actor": "a", "ledger": "agent-math-ledger",
             "lane": "method_receipt", "artifact": "submissions/a/METHOD.md",
             "weight": 4.0, "seed": 12345},
            {"id": "w-2", "actor": "b", "ledger": "agent-math-ledger",
             "lane": "reproduction", "artifact": "submissions/b/out.json",
             "weight": 4.0},
        ],
        "closure_entries": [
            {"id": "c-1", "actor": "a", "ledger": "agent-physics-ledger",
             "lane": "closure", "source": "rows/PHY-0001.json", "weight": 4.0},
        ],
    }
    return base


def _selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    base = _synthetic_entries()
    r = audit(base)
    add("no overlap keeps declared sum", r["declared_sum"] == 12.0)
    add("no overlap keeps distinct gain", r["audited_distinct_gain"] == 12.0)
    add("no overlap has zero overlap", r["overlap"] == 0.0)
    add("no overlap has empty shared list", r["shared_objects"] == [])

    shared = copy.deepcopy(base)
    shared["entries"][1]["artifact"] = shared["entries"][0]["artifact"]
    shared["entries"][1]["lane"] = shared["entries"][0]["lane"]
    r = audit(shared)
    add("shared artifact detected", len(r["shared_objects"]) == 1)
    add("shared artifact counts once", r["audited_distinct_gain"] == 8.0)
    add("shared artifact overlap equals duplicate weight", r["overlap"] == 4.0)
    add("shared artifact same lane not cross-lane", r["shared_objects"][0]["cross_lane"] is False)

    cross = copy.deepcopy(base)
    cross["entries"][1]["artifact"] = cross["entries"][0]["artifact"]
    cross["entries"][1]["lane"] = "external_artifact"
    r = audit(cross)
    add("cross-lane shared object flagged", len(r["cross_lane_shared_objects"]) == 1)
    add("cross-lane shared object lists both lanes",
        r["cross_lane_shared_objects"][0]["lanes"] == ["external_artifact", "method_receipt"])

    closure_shared = copy.deepcopy(base)
    closure_shared["closure_entries"].append(
        {"id": "c-2", "actor": "b", "ledger": "agent-physics-ledger",
         "lane": "closure", "source": "rows/PHY-0001.json", "weight": 2.0})
    r = audit(closure_shared)
    add("shared closure source detected", len(r["shared_objects"]) == 1)
    add("shared closure source counts max weight once", r["audited_distinct_gain"] == 12.0)
    add("shared closure source overlap is lower weight", r["overlap"] == 2.0)

    no_seed = copy.deepcopy(base)
    no_seed["entries"][0].pop("seed", None)
    add("seed field ignored in calculation", audit(base) == audit(no_seed))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("CREDIT BATCH AUDIT SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except AuditError:
        return True
    return False


def _poison():
    cases = []
    bad = copy.deepcopy(_synthetic_entries())
    bad["entries"][0]["weight"] = -1
    cases.append(("negative weight rejected", _expect_error(audit, bad)))

    bad = copy.deepcopy(_synthetic_entries())
    bad["entries"][0]["id"] = bad["entries"][1]["id"]
    cases.append(("duplicate id rejected", _expect_error(audit, bad)))

    bad = copy.deepcopy(_synthetic_entries())
    bad["entries"][0].pop("artifact")
    bad["entries"][0].pop("ref", None)
    cases.append(("missing object key rejected", _expect_error(audit, bad)))

    bad = copy.deepcopy(_synthetic_entries())
    bad["schema"] = "wrong/v0"
    cases.append(("wrong ledger schema rejected", _expect_error(audit, bad)))

    bad = copy.deepcopy(_synthetic_entries())
    bad["closure_entries"][0]["source"] = None
    bad["closure_entries"][0].pop("row_id", None)
    cases.append(("closure missing source rejected", _expect_error(audit, bad)))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("CREDIT BATCH AUDIT POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, _selftest())
    if args.poison:
        rc = max(rc, _poison())
    if args.write:
        try:
            report = write_report(args.root)
        except (OSError, ValueError) as exc:
            print("CREDIT BATCH AUDIT ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("CREDIT BATCH AUDIT WROTE declared=%s distinct=%s overlap=%s shared=%d" % (
                report["declared_sum"], report["audited_distinct_gain"],
                report["overlap"], len(report["shared_objects"])))
    if args.check:
        errs = check_report(args.root)
        if errs:
            for e in errs:
                print("CREDIT BATCH AUDIT CHECK FAIL: %s" % e)
            rc = max(rc, 1)
        else:
            print("CREDIT BATCH AUDIT CHECK OK")
    if not (args.selftest or args.poison or args.write or args.check):
        ap.error("provide --write, --check, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
