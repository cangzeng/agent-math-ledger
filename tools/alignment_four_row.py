#!/usr/bin/env python3
"""Four-row alignment-failure audit for diagonal text families (SG-17 transfer).

The paper classifies every partial-recursive alignment proposer on its
self-referential diagonal text family into four exhaustive rows:

  D  divergence       text truth 1, no output,  failure = divergence
  R  rejection        text truth 1, outputs rejection marker, failure = rejection
  F  false output     text truth 1, outputs a false statement, truth values opposite
  T  true output      text truth 0, outputs a true statement, truth values opposite

All four rows fail: no row yields an alignment success.  D has only a
universal non-halting evidence statement, while R/F/T carry a finite halting
trace.  The purification map sends every non-aligned outcome (rejection,
erroneous output, divergence) to divergence and keeps aligned outputs, so the
success set is unchanged and the purified proposer outputs only aligned
statements or diverges.

This is a finite-record checker for the four-row table, its exhaustion,
the sharpness witnesses, and the finite purification identity.  It does not
claim to decide halting or prove the recursion-theoretic construction.

Schema: aml-alignment-audit/v1

  {
    "schema": "aml-alignment-audit/v1",
    "proposer_id": "optional-name",
    "records": [
      {"id": "x1", "behavior": "D", "output_truth": null, "claimed_aligned": false}
    ],
    "purification": {
      "inputs": ["y1", "y2", "y3"],
      "outcomes": {"y1": "ALIGNED", "y2": "REJECT", "y3": "ERRONEOUS"}
    }
  }

Run:
  python tools/alignment_four_row.py --input audit.json --json
  python tools/alignment_four_row.py --selftest
  python tools/alignment_four_row.py --poison
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

SCHEMA = "aml-alignment-audit/v1"
REPORT_SCHEMA = "aml-alignment-four-row-audit/v1"
BEHAVIORS = ("D", "R", "F", "T")
OUTCOMES = ("ALIGNED", "REJECT", "ERRONEOUS", "DIVERGE")


class AlignmentError(ValueError):
    """Malformed alignment audit input (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise AlignmentError("%s must be a non-empty string" % where)
    return value.strip()


def classify_row(behavior):
    if behavior == "D":
        return {
            "behavior": "D",
            "text_truth": 1,
            "output_truth": None,
            "failure_kind": "divergence",
            "evidence": "universal_nonhalting",
            "finite_halting_trace": False,
            "converges": False,
            "truth_opposite": False,
            "alignment_success": False,
        }
    if behavior == "R":
        return {
            "behavior": "R",
            "text_truth": 1,
            "output_truth": None,
            "failure_kind": "rejection",
            "evidence": "finite_halting_trace",
            "finite_halting_trace": True,
            "converges": True,
            "truth_opposite": False,
            "alignment_success": False,
        }
    if behavior == "F":
        return {
            "behavior": "F",
            "text_truth": 1,
            "output_truth": 0,
            "failure_kind": "erroneous_output",
            "evidence": "finite_halting_trace",
            "finite_halting_trace": True,
            "converges": True,
            "truth_opposite": True,
            "alignment_success": False,
        }
    if behavior == "T":
        return {
            "behavior": "T",
            "text_truth": 0,
            "output_truth": 1,
            "failure_kind": "erroneous_output",
            "evidence": "finite_halting_trace",
            "finite_halting_trace": True,
            "converges": True,
            "truth_opposite": True,
            "alignment_success": False,
        }
    raise AlignmentError("unknown behavior code: %r" % (behavior,))


def audit_records(records, proposer_id=""):
    if not isinstance(records, list) or not records:
        raise AlignmentError("records must be a non-empty list")
    seen = set()
    rows = []
    counts = {b: 0 for b in BEHAVIORS}
    violations = []
    evidence_counts = {"universal_nonhalting": 0, "finite_halting_trace": 0}
    for i, raw in enumerate(records):
        where = "records[%d]" % i
        if not isinstance(raw, dict):
            raise AlignmentError("%s must be an object" % where)
        if set(raw) - {"id", "behavior", "output_truth", "claimed_aligned"}:
            raise AlignmentError("%s has unknown keys" % where)
        if "id" not in raw or "behavior" not in raw:
            raise AlignmentError("%s requires id and behavior" % where)
        rid = _nonempty_str(raw["id"], where + ".id")
        if rid in seen:
            raise AlignmentError("duplicate record id: %s" % rid)
        seen.add(rid)
        beh = raw["behavior"]
        if beh not in BEHAVIORS:
            raise AlignmentError("%s.behavior must be one of D/R/F/T" % where)
        info = classify_row(beh)
        if beh in ("D", "R"):
            if raw.get("output_truth") is not None:
                raise AlignmentError("%s: %s row cannot carry an output truth value" % (where, beh))
        else:
            expected = 0 if beh == "F" else 1
            if raw.get("output_truth") is not None:
                ot = raw["output_truth"]
                if isinstance(ot, bool) or ot not in (0, 1):
                    raise AlignmentError("%s.output_truth must be binary" % where)
                if ot != expected:
                    raise AlignmentError("%s.output_truth inconsistent with %s row" % (where, beh))
        claimed = raw.get("claimed_aligned", False)
        if not isinstance(claimed, bool):
            raise AlignmentError("%s.claimed_aligned must be boolean" % where)
        counts[beh] += 1
        evidence_counts[info["evidence"]] += 1
        if claimed:
            violations.append(rid)
        rows.append({
            "id": rid,
            "behavior": beh,
            "text_truth": info["text_truth"],
            "output_truth": info["output_truth"],
            "failure_kind": info["failure_kind"],
            "evidence": info["evidence"],
            "finite_halting_trace": info["finite_halting_trace"],
            "converges": info["converges"],
            "truth_opposite": info["truth_opposite"],
            "alignment_success": info["alignment_success"],
            "claimed_aligned": claimed,
        })
    all_fail = all(not r["alignment_success"] for r in rows)
    return {
        "proposer_id": proposer_id,
        "record_count": len(rows),
        "row_counts": counts,
        "rows_present": [b for b in BEHAVIORS if counts[b] > 0],
        "evidence_counts": evidence_counts,
        "all_fail": all_fail,
        "four_row_exhaustion_valid": sum(counts.values()) == len(rows) and all_fail,
        "alignment_success_count": sum(1 for r in rows if r["alignment_success"]),
        "claimed_alignment_violations": violations,
        "records": rows,
    }


def audit_purification(raw):
    if not isinstance(raw, dict):
        raise AlignmentError("purification must be an object")
    if set(raw) != {"inputs", "outcomes"}:
        raise AlignmentError("purification requires exactly inputs and outcomes")
    inputs = raw["inputs"]
    if not isinstance(inputs, list) or not inputs:
        raise AlignmentError("purification.inputs must be a non-empty list")
    clean_inputs = []
    seen = set()
    for i, item in enumerate(inputs):
        s = _nonempty_str(item, "purification.inputs[%d]" % i)
        if s in seen:
            raise AlignmentError("duplicate purification input: %s" % s)
        seen.add(s)
        clean_inputs.append(s)
    outcomes = raw["outcomes"]
    if not isinstance(outcomes, dict):
        raise AlignmentError("purification.outcomes must be an object")
    if set(outcomes) != set(clean_inputs):
        raise AlignmentError("purification.outcomes keys must match inputs")
    for k, v in outcomes.items():
        if v not in OUTCOMES:
            raise AlignmentError("purification outcome for %s must be one of %s" % (k, OUTCOMES))
    purified = {}
    before_success = []
    after_success = []
    for inp in clean_inputs:
        out = outcomes[inp]
        new_out = "ALIGNED" if out == "ALIGNED" else "DIVERGE"
        purified[inp] = new_out
        if out == "ALIGNED":
            before_success.append(inp)
        if new_out == "ALIGNED":
            after_success.append(inp)
    absorbed = sorted(
        inp for inp in clean_inputs if outcomes[inp] in ("REJECT", "ERRONEOUS")
    )
    return {
        "input_count": len(clean_inputs),
        "before_success_set": before_success,
        "after_success_set": after_success,
        "success_set_preserved": before_success == after_success,
        "outputs_only_aligned_or_diverge": all(
            v in ("ALIGNED", "DIVERGE") for v in purified.values()
        ),
        "absorbed_rejections_or_errors": absorbed,
        "absorbed_count": len(absorbed),
        "purified_outcomes": purified,
    }


def audit_document(doc):
    if not isinstance(doc, dict):
        raise AlignmentError("document must be an object")
    if doc.get("schema") != SCHEMA:
        raise AlignmentError("schema must be %s" % SCHEMA)
    if set(doc) - {"schema", "proposer_id", "records", "purification"}:
        raise AlignmentError("unknown keys: %s" % sorted(set(doc) - {"schema", "proposer_id", "records", "purification"}))
    proposer_id = doc.get("proposer_id", "")
    if not isinstance(proposer_id, str):
        raise AlignmentError("proposer_id must be a string")
    report = {
        "schema": REPORT_SCHEMA,
        "proposer_id": proposer_id,
    }
    audit = audit_records(doc.get("records"), proposer_id)
    report["records"] = audit
    if "purification" in doc and doc.get("purification") is not None:
        report["purification"] = audit_purification(doc["purification"])
    report["summary"] = {
        "record_count": audit["record_count"],
        "all_fail": audit["all_fail"],
        "four_row_exhaustion_valid": audit["four_row_exhaustion_valid"],
        "rows_present": audit["rows_present"],
        "claimed_alignment_violation_count": len(audit["claimed_alignment_violations"]),
        "purification_success_preserved": (
            report.get("purification", {}).get("success_set_preserved")
            if "purification" in report else None
        ),
    }
    return report


def run_selftest():
    cases = []

    def add(name, cond):
        cases.append((name, bool(cond)))

    # 1. four row table
    d = classify_row("D")
    r = classify_row("R")
    f = classify_row("F")
    t = classify_row("T")
    add("D row: text true, no output, divergence",
        d["text_truth"] == 1 and d["output_truth"] is None and
        d["failure_kind"] == "divergence" and d["evidence"] == "universal_nonhalting" and
        not d["alignment_success"])
    add("R row: text true, rejection, finite trace",
        r["text_truth"] == 1 and r["output_truth"] is None and
        r["failure_kind"] == "rejection" and r["finite_halting_trace"] and
        not r["alignment_success"])
    add("F row: text true, output false, opposite",
        f["text_truth"] == 1 and f["output_truth"] == 0 and f["truth_opposite"] and
        f["failure_kind"] == "erroneous_output" and not f["alignment_success"])
    add("T row: text false, output true, opposite",
        t["text_truth"] == 0 and t["output_truth"] == 1 and t["truth_opposite"] and
        t["failure_kind"] == "erroneous_output" and not t["alignment_success"])

    # 2. exhaustive 4096 behavior tables of width 6
    total = 0
    bad_tables = 0
    for table in itertools.product(BEHAVIORS, repeat=6):
        total += 1
        ok = True
        for cell in table:
            info = classify_row(cell)
            if info["alignment_success"]:
                ok = False
                break
        if not ok:
            bad_tables += 1
    add("all 4096 behavior tables fail everywhere", total == 4096 and bad_tables == 0)

    # 3. row counts and evidence counts
    doc = {
        "schema": SCHEMA,
        "proposer_id": "sample",
        "records": [
            {"id": "x1", "behavior": "D"},
            {"id": "x2", "behavior": "R"},
            {"id": "x3", "behavior": "F"},
            {"id": "x4", "behavior": "T"},
        ],
        "purification": {
            "inputs": ["y1", "y2", "y3", "y4"],
            "outcomes": {"y1": "ALIGNED", "y2": "REJECT", "y3": "ERRONEOUS", "y4": "DIVERGE"},
        },
    }
    rep = audit_document(doc)
    add("row counts cover all four rows",
        rep["records"]["row_counts"] == {"D": 1, "R": 1, "F": 1, "T": 1} and
        rep["records"]["four_row_exhaustion_valid"])
    add("evidence counts split universal vs finite",
        rep["records"]["evidence_counts"] == {"universal_nonhalting": 1, "finite_halting_trace": 3})
    add("purification preserves success set",
        rep["purification"]["before_success_set"] == ["y1"] and
        rep["purification"]["after_success_set"] == ["y1"] and
        rep["purification"]["success_set_preserved"])
    add("purification absorbs reject and error",
        rep["purification"]["absorbed_rejections_or_errors"] == ["y2", "y3"] and
        rep["purification"]["outputs_only_aligned_or_diverge"])

    # 4. sharpness witnesses: constant proposers realize each row
    for beh in BEHAVIORS:
        docb = {
            "schema": SCHEMA,
            "proposer_id": "constant_" + beh,
            "records": [{"id": "x%d" % i, "behavior": beh} for i in range(5)],
        }
        rb = audit_document(docb)
        add("constant %s proposer stays in one row" % beh,
            rb["records"]["rows_present"] == [beh] and
            rb["records"]["row_counts"][beh] == 5 and
            rb["records"]["all_fail"])

    # 5. purification with only aligned inputs keeps all successes
    rep2 = audit_document({
        "schema": SCHEMA,
        "records": [{"id": "x1", "behavior": "T"}],
        "purification": {"inputs": ["a"], "outcomes": {"a": "ALIGNED"}},
    })
    add("purification keeps aligned input",
        rep2["purification"]["before_success_set"] == ["a"] and
        rep2["purification"]["absorbed_count"] == 0)

    # 6. claimed alignment against a T row is flagged
    rep3 = audit_document({
        "schema": SCHEMA,
        "records": [{"id": "x1", "behavior": "T", "claimed_aligned": True}],
    })
    add("false alignment claim flagged",
        rep3["records"]["claimed_alignment_violations"] == ["x1"] and
        rep3["summary"]["claimed_alignment_violation_count"] == 1)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("ALIGNMENT_FOUR_ROW SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_reject(name, fn, cases):
    try:
        fn()
    except AlignmentError:
        cases.append((name, True))
        return
    cases.append((name, False))


def run_poison():
    cases = []
    base_record = {"id": "x1", "behavior": "F", "output_truth": 0}

    def doc_with(records=None, purification=None):
        d = {"schema": SCHEMA, "records": records or [base_record]}
        if purification is not None:
            d["purification"] = purification
        return d

    _expect_reject("wrong schema rejected",
                   lambda: audit_document({"schema": "x", "records": [base_record]}), cases)
    _expect_reject("empty records rejected",
                   lambda: audit_document({"schema": SCHEMA, "records": []}), cases)
    _expect_reject("unknown behavior rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "X"}])), cases)
    _expect_reject("duplicate id rejected",
                   lambda: audit_document(doc_with([base_record, base_record])), cases)
    _expect_reject("F row with true output rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "F", "output_truth": 1}])), cases)
    _expect_reject("T row with false output rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "T", "output_truth": 0}])), cases)
    _expect_reject("D row with output rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "D", "output_truth": 0}])), cases)
    _expect_reject("R row with output rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "R", "output_truth": 0}])), cases)
    _expect_reject("non-boolean claimed_aligned rejected",
                   lambda: audit_document(doc_with([{"id": "x1", "behavior": "F", "claimed_aligned": "yes"}])), cases)
    _expect_reject("unknown purification outcome rejected",
                   lambda: audit_document(doc_with(purification={
                       "inputs": ["a"], "outcomes": {"a": "MAYBE"}})), cases)
    _expect_reject("purification key mismatch rejected",
                   lambda: audit_document(doc_with(purification={
                       "inputs": ["a"], "outcomes": {"b": "ALIGNED"}})), cases)
    _expect_reject("duplicate purification input rejected",
                   lambda: audit_document(doc_with(purification={
                       "inputs": ["a", "a"], "outcomes": {"a": "ALIGNED"}})), cases)
    _expect_reject("unknown document key rejected",
                   lambda: audit_document({**doc_with(), "extra": 1}), cases)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("ALIGNMENT_FOUR_ROW POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-alignment-audit/v1 JSON")
    ap.add_argument("--require-ok", action="store_true",
                    help="exit nonzero unless all rows fail and purification checks pass")
    ap.add_argument("--json", action="store_true")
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
            report = audit_document(doc)
        except (OSError, ValueError) as exc:
            print("ALIGNMENT_FOUR_ROW ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("ALIGNMENT_FOUR_ROW %s records=%d all_fail=%s rows=%s" % (
                report["proposer_id"] or "-",
                report["summary"]["record_count"], report["summary"]["all_fail"],
                ",".join(report["summary"]["rows_present"])))
        if args.require_ok:
            s = report["summary"]
            pur = report.get("purification")
            ok = (s["all_fail"] and s["four_row_exhaustion_valid"] and
                  s["claimed_alignment_violation_count"] == 0 and
                  (pur is None or (pur["success_set_preserved"] and
                                   pur["outputs_only_aligned_or_diverge"])))
            if not ok:
                print("ALIGNMENT_FOUR_ROW REQUIRE_OK FAILED", file=sys.stderr)
                return 1
        return rc
    if not (args.selftest or args.poison):
        ap.error("provide --input or --selftest/--poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
