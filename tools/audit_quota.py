#!/usr/bin/env python3
"""Worst-case audit delay and per-round quota calculator (advisory).

Input JSON (`aml-audit-quota/v1`):

  {
    "schema": "aml-audit-quota/v1",
    "writers": [
      {"id": "w1", "rows": 13, "cost_per_row": 1.0},
      {"id": "w2", "rows": 7}
    ],
    "quota_per_round": 4,
    "target_delay": 5
  }

Given m writers with n_i rows each and a total per-round audit quota q, the
minimum worst-case delay is

  D* = min { D >= 1 : sum_i ceil(n_i / D) <= q }.

If q < m, ceil(n_i / D) >= 1 for every writer at every finite D, so no finite
delay guarantee exists.  The per-round allocation at a chosen D is
k_i = ceil(n_i / D), and its per-row-weighted budget is

  B_min(D) = sum_i c_i ceil(n_i / D).

The calculations are read-only and advisory.

Run:
  python tools/audit_quota.py --input plan.json --json
  python tools/audit_quota.py --selftest
  python tools/audit_quota.py --poison
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

INPUT_SCHEMA = "aml-audit-quota/v1"
REPORT_SCHEMA = "aml-audit-quota-report/v1"


class AuditQuotaError(ValueError):
    """Malformed audit-quota input (fail closed)."""


def _positive_int(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise AuditQuotaError("%s must be a positive integer" % where)
    return value


def _positive_number(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AuditQuotaError("%s must be a number" % where)
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise AuditQuotaError("%s must be finite and > 0" % where)
    return value


def validate_document(doc):
    if not isinstance(doc, dict):
        raise AuditQuotaError("document must be an object")
    if doc.get("schema") != INPUT_SCHEMA:
        raise AuditQuotaError("schema must be %s" % INPUT_SCHEMA)
    raw = doc.get("writers")
    if not isinstance(raw, list) or not raw:
        raise AuditQuotaError("writers must be a non-empty list")
    seen = set()
    writers = []
    for i, item in enumerate(raw):
        where = "writers[%d]" % i
        if not isinstance(item, dict):
            raise AuditQuotaError("%s must be an object" % where)
        wid = item.get("id")
        if not isinstance(wid, str) or not wid.strip():
            raise AuditQuotaError("%s.id must be a non-empty string" % where)
        wid = wid.strip()
        if wid in seen:
            raise AuditQuotaError("duplicate writer id: %s" % wid)
        seen.add(wid)
        rows = _positive_int(item.get("rows"), where + ".rows")
        cost = _positive_number(item.get("cost_per_row", 1.0), where + ".cost_per_row")
        writers.append({"id": wid, "rows": rows, "cost_per_row": cost})
    quota = _positive_int(doc.get("quota_per_round"), "quota_per_round")
    target = doc.get("target_delay")
    if target is not None:
        target = _positive_int(target, "target_delay")
    return writers, quota, target


def quota_needed(writers, delay):
    if isinstance(delay, bool) or not isinstance(delay, int) or delay < 1:
        raise AuditQuotaError("delay must be a positive integer")
    return sum((w["rows"] + delay - 1) // delay for w in writers)


def minimum_delay(writers, quota):
    """Return the minimum finite D, or None when quota < number of writers."""
    if quota < len(writers):
        return None
    high = max(w["rows"] for w in writers)
    low = 1
    while low < high:
        mid = (low + high) // 2
        if quota_needed(writers, mid) <= quota:
            high = mid
        else:
            low = mid + 1
    return low


def minimum_budget(writers, delay):
    if isinstance(delay, bool) or not isinstance(delay, int) or delay < 1:
        raise AuditQuotaError("delay must be a positive integer")
    return sum(w["cost_per_row"] * ((w["rows"] + delay - 1) // delay) for w in writers)


def evaluate(doc):
    writers, quota, target = validate_document(doc)
    m = len(writers)
    d_star = minimum_delay(writers, quota)
    report = {
        "schema": REPORT_SCHEMA,
        "writer_count": m,
        "row_count": sum(w["rows"] for w in writers),
        "quota_per_round": quota,
        "finite_delay_guarantee": d_star is not None,
        "failure_reason": None if d_star is not None else "quota_below_writer_count",
        "minimum_worst_case_delay": d_star,
        "allocation_at_minimum_delay": None,
        "budget_at_minimum_delay": None,
        "target_delay": target,
        "target_delay_feasible": None,
        "target_allocation": None,
        "target_budget": None,
        "unused_quota_at_target": None,
    }
    if d_star is None:
        return report

    def allocation_for(delay):
        out = []
        for w in sorted(writers, key=lambda x: x["id"]):
            k = (w["rows"] + delay - 1) // delay
            out.append({
                "id": w["id"],
                "rows": w["rows"],
                "audits_per_round": k,
                "cost_per_row": w["cost_per_row"],
                "round_budget": w["cost_per_row"] * k,
            })
        return out

    alloc_star = allocation_for(d_star)
    report["allocation_at_minimum_delay"] = alloc_star
    report["budget_at_minimum_delay"] = sum(a["round_budget"] for a in alloc_star)
    report["quota_used_at_minimum_delay"] = sum(a["audits_per_round"] for a in alloc_star)

    if target is not None:
        alloc_target = allocation_for(target)
        used = sum(a["audits_per_round"] for a in alloc_target)
        report["target_allocation"] = alloc_target
        report["target_delay_feasible"] = used <= quota
        report["target_budget"] = sum(a["round_budget"] for a in alloc_target)
        report["unused_quota_at_target"] = quota - used

    return report


def run_selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    doc = {
        "schema": INPUT_SCHEMA,
        "writers": [
            {"id": "w1", "rows": 5, "cost_per_row": 1.0},
            {"id": "w2", "rows": 3, "cost_per_row": 2.0},
            {"id": "w3", "rows": 2, "cost_per_row": 3.0},
        ],
        "quota_per_round": 3,
        "target_delay": 2,
    }
    r = evaluate(doc)
    add("quota 3 with 3 writers has finite delay", r["finite_delay_guarantee"] is True)
    add("minimum delay for rows 5,3,2 quota 3 is 5", r["minimum_worst_case_delay"] == 5)
    add("allocation at D*=5 sums to 3", sum(a["audits_per_round"] for a in r["allocation_at_minimum_delay"]) == 3)
    add("budget at D*=5 is 6", abs(r["budget_at_minimum_delay"] - 6.0) < 1e-12)
    add("target delay 2 is infeasible under quota 3", r["target_delay_feasible"] is False)
    add("target delay 2 budget is 10", abs(r["target_budget"] - 10.0) < 1e-12)

    doc2 = dict(doc)
    doc2["quota_per_round"] = 4
    doc2.pop("target_delay", None)
    r2 = evaluate(doc2)
    add("quota 4 raises minimum delay result to 3", r2["minimum_worst_case_delay"] == 3)
    add("allocation at D*=3 uses 4 quota", sum(a["audits_per_round"] for a in r2["allocation_at_minimum_delay"]) == 4)

    doc3 = dict(doc)
    doc3["quota_per_round"] = 2
    doc3.pop("target_delay", None)
    r3 = evaluate(doc3)
    add("quota below writer count has no finite guarantee", r3["finite_delay_guarantee"] is False and r3["minimum_worst_case_delay"] is None)
    add("quota below writer count states reason", r3["failure_reason"] == "quota_below_writer_count")

    # Budget monotonicity with delay.
    budgets = [minimum_budget([{"id": "a", "rows": 7, "cost_per_row": 1.5},
                               {"id": "b", "rows": 4, "cost_per_row": 2.0}], d) for d in range(1, 9)]
    add("minimum budget is non-increasing in delay", all(budgets[i] >= budgets[i + 1] - 1e-12 for i in range(len(budgets) - 1)))

    # Binary search cross-check by brute force on several small cases.
    ok_brute = True
    for rows in ([1, 1, 1], [5, 2, 4], [9, 7, 1, 3], [2, 2, 2, 2]):
        writers = [{"id": "w%d" % i, "rows": n, "cost_per_row": 1.0} for i, n in enumerate(rows)]
        for quota in range(1, sum(rows) + 2):
            brute = None
            if quota >= len(rows):
                for d in range(1, max(rows) + 1):
                    if quota_needed(writers, d) <= quota:
                        brute = d
                        break
            if minimum_delay(writers, quota) != brute:
                ok_brute = False
    add("binary search matches brute force on small grids", ok_brute)

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("AUDIT_QUOTA SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except AuditQuotaError:
        return True
    return False


def run_poison():
    base = {
        "schema": INPUT_SCHEMA,
        "writers": [{"id": "w1", "rows": 2}],
        "quota_per_round": 1,
    }
    cases = []
    cases.append(("bad schema rejected", _expect_error(evaluate, {"schema": "x", "writers": [], "quota_per_round": 1})))
    cases.append(("empty writers rejected", _expect_error(evaluate, dict(base, writers=[]))))
    cases.append(("zero quota rejected", _expect_error(evaluate, dict(base, quota_per_round=0))))
    cases.append(("negative rows rejected", _expect_error(evaluate, dict(base, writers=[{"id": "w", "rows": 0}]))))
    cases.append(("duplicate writer id rejected", _expect_error(evaluate, dict(base, writers=[{"id": "w", "rows": 1}, {"id": "w", "rows": 2}]))))
    cases.append(("zero cost rejected", _expect_error(evaluate, dict(base, writers=[{"id": "w", "rows": 2, "cost_per_row": 0}]))))
    cases.append(("boolean quota rejected", _expect_error(evaluate, dict(base, quota_per_round=True))))
    cases.append(("quota below writers is not promised finite", (
        evaluate({
            "schema": INPUT_SCHEMA,
            "writers": [{"id": "a", "rows": 3}, {"id": "b", "rows": 2}],
            "quota_per_round": 1,
        })["finite_delay_guarantee"] is False)))
    cases.append(("target delay 0 rejected", _expect_error(evaluate, dict(base, target_delay=0))))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("AUDIT_QUOTA POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-audit-quota/v1 JSON")
    ap.add_argument("--json", action="store_true", help="print JSON report")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, run_selftest())
    if args.poison:
        rc = max(rc, run_poison())
    if args.input:
        try:
            doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
            report = evaluate(doc)
        except (OSError, ValueError) as exc:
            print("AUDIT_QUOTA ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("AUDIT_QUOTA finite=%s D*=%s budget=%s" % (
                report["finite_delay_guarantee"],
                report["minimum_worst_case_delay"],
                report["budget_at_minimum_delay"]))
        return 0
    if not (args.selftest or args.poison):
        ap.error("provide --input, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
