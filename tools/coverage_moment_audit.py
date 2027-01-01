#!/usr/bin/env python3
"""Coverage-multiplicity moment audit (GB-M transfer).

This tool treats a finite universe U and a finite family of covering sets
S_1,...,S_M as an abstract covering system.  For each point x let r(x) be the
number of sets containing x, and define the combinatorial moments

  m_j = sum_x C(r(x), j),  j >= 1,

with C(r,j)=0 when r<j.  For a cover (r(x)>=1 everywhere), write
m_1 = sum_x r(x) = N + E, E = qN + s, 0 <= s < N.  The tool computes:

  * m_1..m_4 and the staircase lower bounds
      (N-s) C(q+1,j) + s C(q+2,j);
  * gap_j = m_j - lower_bound_j for j=1..4;
  * the variance-excess check gap_2 = 1/2 ( sum_x (r(x)-mu)^2 - s(N-s)/N );
  * two-value balance (multiplicities only q+1 and q+2);
  * the uniform r-fold cover criterion m_1 = rN and m_2 = N C(r,2).

The default mode reads `data/gate-support-audit.json` and audits the incidence
of named CI gate steps over the gate-support feature vocabulary.  The moment
staircase is a combinatorial fact about finite covers; the Hamming-space
overlap-polynomial and parity-plateau theorems are not transferred here.

Run:
  python tools/coverage_moment_audit.py --root . --write
  python tools/coverage_moment_audit.py --root . --check
  python tools/coverage_moment_audit.py --input cover.json --json
  python tools/coverage_moment_audit.py --selftest
  python tools/coverage_moment_audit.py --poison
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

INPUT_SCHEMA = "aml-coverage-cover/v1"
REPORT_SCHEMA = "aml-coverage-moment-audit/v1"
GATE_SUPPORT_REPORT_REL = "data/gate-support-audit.json"
GATE_SUPPORT_SCHEMA = "aml-gate-support-audit/v1"
OUTPUT_REL = "data/coverage-moment-audit.json"
TOL = 1e-8


class CoverageError(ValueError):
    """Malformed coverage input (fail closed)."""


def _comb(n, k):
    if k < 0 or n < k:
        return 0
    return math.comb(n, k)


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise CoverageError("%s must be a non-empty string" % where)
    return value.strip()


def audit_coverage(universe, sets):
    if not isinstance(universe, list) or not universe:
        raise CoverageError("universe must be a non-empty list")
    uni = []
    seen = set()
    for i, point in enumerate(universe):
        p = _nonempty_str(point, "universe[%d]" % i)
        if p in seen:
            raise CoverageError("duplicate universe point: %s" % p)
        seen.add(p)
        uni.append(p)
    if not isinstance(sets, list) or not sets:
        raise CoverageError("sets must be a non-empty list")

    normalized_sets = []
    for i, raw in enumerate(sets):
        if not isinstance(raw, list):
            raise CoverageError("sets[%d] must be a list" % i)
        clean = set()
        for j, member in enumerate(raw):
            m = _nonempty_str(member, "sets[%d][%d]" % (i, j))
            if m not in seen:
                raise CoverageError("sets[%d] contains unknown point %s" % (i, m))
            clean.add(m)
        normalized_sets.append(clean)

    counts = {p: 0 for p in uni}
    for member_set in normalized_sets:
        for point in member_set:
            counts[point] += 1

    n = len(uni)
    total_incidence = sum(counts.values())
    moments = {}
    for j in range(1, 5):
        moments[j] = sum(_comb(counts[p], j) for p in uni)

    histogram_counts = {}
    for count in counts.values():
        histogram_counts[count] = histogram_counts.get(count, 0) + 1
    histogram = {str(k): histogram_counts[k] for k in sorted(histogram_counts)}

    uncovered = sorted(p for p in uni if counts[p] == 0)
    coverage_ok = not uncovered
    report = {
        "universe_size": n,
        "set_count": len(normalized_sets),
        "nonempty_set_count": sum(1 for s in normalized_sets if s),
        "total_incidences": total_incidence,
        "coverage_ok": coverage_ok,
        "uncovered_points": uncovered[:100],
        "uncovered_count": len(uncovered),
        "histogram": histogram,
        "moments": {"m%d" % j: moments[j] for j in range(1, 5)},
        "staircase_applicable": coverage_ok,
        "q": None,
        "s": None,
        "mean_multiplicity": None,
        "lower_bounds": None,
        "gaps": None,
        "two_value_balanced": None,
        "variance_excess": None,
        "variance_identity_holds": None,
        "uniform_cover": None,
    }
    if not coverage_ok:
        return report

    e = total_incidence - n
    q, s = divmod(e, n)
    mu = total_incidence / float(n)
    lower = {}
    gaps = {}
    for j in range(1, 5):
        lb = (n - s) * _comb(q + 1, j) + s * _comb(q + 2, j)
        lower[j] = lb
        gaps[j] = moments[j] - lb
        if gaps[j] < 0:
            raise CoverageError("internal error: negative staircase gap at j=%d" % j)
    two_value = (
        all(counts[p] in (q + 1, q + 2) for p in uni)
        and sum(1 for p in uni if counts[p] == q + 1) == n - s
        and sum(1 for p in uni if counts[p] == q + 2) == s
    )
    var_sum = math.fsum((counts[p] - mu) ** 2 for p in uni)
    variance_excess = 0.5 * (var_sum - s * (n - s) / float(n))
    identity_holds = abs(gaps[2] - variance_excess) <= TOL
    if not identity_holds:
        raise CoverageError(
            "internal error: second-moment gap %r != variance excess %r"
            % (gaps[2], variance_excess)
        )
    uniform_r = None
    if total_incidence % n == 0:
        candidate = total_incidence // n
        if candidate >= 1:
            uniform_r = candidate
    criterion_m1 = uniform_r is not None
    criterion_m2 = uniform_r is not None and moments[2] == n * _comb(uniform_r, 2)
    uniform = {
        "is_uniform": bool(criterion_m1 and criterion_m2),
        "r": uniform_r if criterion_m1 else None,
        "m1_criterion_holds": bool(criterion_m1),
        "m2_criterion_holds": bool(criterion_m2),
        "expected_m2": (n * _comb(uniform_r, 2)) if criterion_m1 else None,
    }

    report.update({
        "q": q,
        "s": s,
        "mean_multiplicity": mu,
        "lower_bounds": {"lb%d" % j: lower[j] for j in range(1, 5)},
        "gaps": {"gap%d" % j: gaps[j] for j in range(1, 5)},
        "two_value_balanced": bool(two_value),
        "variance_excess": variance_excess,
        "variance_identity_holds": bool(identity_holds),
        "uniform_cover": uniform,
    })
    return report


def validate_cover_document(doc):
    if not isinstance(doc, dict):
        raise CoverageError("document must be an object")
    if doc.get("schema") != INPUT_SCHEMA:
        raise CoverageError("schema must be %s" % INPUT_SCHEMA)
    if "universe" not in doc or "sets" not in doc:
        raise CoverageError("document requires universe and sets")
    return doc["universe"], doc["sets"]


def audit_from_gate_support(report):
    if not isinstance(report, dict):
        raise CoverageError("gate-support report must be an object")
    if report.get("schema") != GATE_SUPPORT_SCHEMA:
        raise CoverageError("gate-support report schema must be %s" % GATE_SUPPORT_SCHEMA)
    vocab = report.get("feature_vocabulary")
    if not isinstance(vocab, dict) or not vocab:
        raise CoverageError("gate-support feature_vocabulary must be a non-empty object")
    gates = report.get("gates")
    if not isinstance(gates, list) or not gates:
        raise CoverageError("gate-support gates must be a non-empty list")
    universe = sorted(vocab.keys())
    sets = []
    for i, gate in enumerate(gates):
        if not isinstance(gate, dict):
            raise CoverageError("gates[%d] must be an object" % i)
        feats = gate.get("features")
        if not isinstance(feats, list) or not all(isinstance(f, str) for f in feats):
            raise CoverageError("gates[%d].features must be a list of strings" % i)
        sets.append(feats)
    audit = audit_coverage(universe, sets)
    audit["source_gate_count"] = len(gates)
    audit["source_nonempty_gate_count"] = sum(1 for gate in gates if gate.get("features"))
    return audit


def build_gate_support_report(gate_report):
    audit = audit_from_gate_support(gate_report)
    return {
        "schema": REPORT_SCHEMA,
        "derived_only": True,
        "source": {
            "path": GATE_SUPPORT_REPORT_REL,
            "schema": GATE_SUPPORT_SCHEMA,
        },
        "audit": audit,
    }


def canonical_bytes(report):
    return (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def run_selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    # Balanced two-value cover: multiplicities (1,2,2,2), N=4, m1=7, q=0, s=3.
    r = audit_coverage(["a", "b", "c", "d"], [["a", "b"], ["c", "d"], ["b", "c", "d"]])
    add("cover ok", r["coverage_ok"] is True)
    add("balanced moments m1=7, m2=3, m3=0, m4=0",
        r["moments"] == {"m1": 7, "m2": 3, "m3": 0, "m4": 0})
    add("balanced q=0, s=3", r["q"] == 0 and r["s"] == 3)
    add("balanced staircase gaps all zero",
        all(r["gaps"]["gap%d" % j] == 0 for j in range(1, 5)))
    add("balanced two-value flag true", r["two_value_balanced"] is True)
    add("balanced variance excess zero", abs(r["variance_excess"]) < 1e-12 and r["variance_identity_holds"])
    add("balanced non-uniform cover", r["uniform_cover"]["is_uniform"] is False)

    # Non-uniform cover: multiplicities (3,2,1), N=3, m1=6, q=1, s=0, mu=2.
    r2 = audit_coverage(["a", "b", "c"], [["a"], ["a", "b"], ["a", "b", "c"]])
    add("unbalanced m1=6, m2=4, m3=1, m4=0",
        r2["moments"] == {"m1": 6, "m2": 4, "m3": 1, "m4": 0})
    add("unbalanced second-moment gap is 1", r2["gaps"]["gap2"] == 1)
    add("unbalanced variance excess is 1", abs(r2["variance_excess"] - 1.0) < 1e-12)
    add("unbalanced variance identity holds", r2["variance_identity_holds"] is True)
    add("unbalanced two-value flag false", r2["two_value_balanced"] is False)

    # Uniform 2-fold cover on 4 points.
    r3 = audit_coverage(["a", "b", "c", "d"], [["a", "b"], ["c", "d"], ["a", "c"], ["b", "d"]])
    add("uniform 2-fold criterion true", r3["uniform_cover"]["is_uniform"] is True and r3["uniform_cover"]["r"] == 2)
    add("uniform histogram only multiplicity 2", r3["histogram"] == {"2": 4})
    add("uniform moments m1=8, m2=4, m3=0, m4=0",
        r3["moments"] == {"m1": 8, "m2": 4, "m3": 0, "m4": 0})

    # Uncovered point makes staircase inapplicable.
    r4 = audit_coverage(["a", "b", "c"], [["a"]])
    add("uncovered point flagged", r4["coverage_ok"] is False and r4["uncovered_points"] == ["b", "c"])
    add("uncovered point disables staircase", r4["staircase_applicable"] is False and r4["gaps"] is None)

    # Synthetic gate-support report integration.
    gate_report = {
        "schema": GATE_SUPPORT_SCHEMA,
        "feature_vocabulary": {"f1": ["x"], "f2": ["y"]},
        "gates": [
            {"name": "g1", "features": ["f1"]},
            {"name": "g2", "features": ["f1", "f2"]},
            {"name": "g3", "features": ["f2"]},
        ],
    }
    ga = audit_from_gate_support(gate_report)
    add("gate-support audit is a uniform 2-fold cover",
        ga["coverage_ok"] is True and ga["uniform_cover"]["is_uniform"] is True
        and ga["universe_size"] == 2 and ga["source_gate_count"] == 3)

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("COVERAGE_MOMENT SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except CoverageError:
        return True
    return False


def run_poison():
    cases = []
    cases.append(("empty universe rejected", _expect_error(audit_coverage, [], [["a"]])))
    cases.append(("duplicate universe point rejected", _expect_error(audit_coverage, ["a", "a"], [["a"]])))
    cases.append(("empty sets rejected", _expect_error(audit_coverage, ["a"], [])))
    cases.append(("unknown point in set rejected", _expect_error(audit_coverage, ["a"], [["b"]])))
    cases.append(("bad cover schema rejected", _expect_error(validate_cover_document, {"schema": "x", "universe": ["a"], "sets": [["a"]]})))
    cases.append(("malformed gate report rejected", _expect_error(audit_from_gate_support, {"schema": "x"})))
    cases.append(("gate features non-list rejected", _expect_error(audit_from_gate_support, {
        "schema": GATE_SUPPORT_SCHEMA,
        "feature_vocabulary": {"f": []},
        "gates": [{"features": "f"}],
    })))
    cases.append(("uncovered point never claimed covered", (
        audit_coverage(["a", "b"], [["a"]])["coverage_ok"] is False)))
    cases.append(("second-moment gap is never negative on valid cover", (
        all(v >= 0 for v in audit_coverage(
            ["a", "b", "c"], [["a"], ["a", "b"], ["a", "b", "c"]]
        )["gaps"].values()))))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("COVERAGE_MOMENT POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--input", help="path to aml-coverage-cover/v1 JSON")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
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
            universe, sets = validate_cover_document(doc)
            audit = audit_coverage(universe, sets)
            out = {"schema": REPORT_SCHEMA, "derived_only": False, "audit": audit}
        except (OSError, ValueError) as exc:
            print("COVERAGE_MOMENT ERROR: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    if args.write or args.check:
        src = Path(args.root) / GATE_SUPPORT_REPORT_REL
        try:
            gate_report = json.loads(src.read_text(encoding="utf-8"))
            report = build_gate_support_report(gate_report)
        except (OSError, ValueError) as exc:
            print("COVERAGE_MOMENT ERROR: %s" % exc, file=sys.stderr)
            return 2
        out = canonical_bytes(report)
        target = Path(args.root) / OUTPUT_REL
        if args.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(out)
            a = report["audit"]
            print("COVERAGE_MOMENT WROTE %s N=%d sets=%d m1=%d m2=%d gaps=%s" % (
                OUTPUT_REL, a["universe_size"], a["set_count"],
                a["moments"]["m1"], a["moments"]["m2"],
                a["gaps"]))
            return 0
        if args.check:
            if not target.exists():
                print("COVERAGE_MOMENT FAIL missing %s" % OUTPUT_REL, file=sys.stderr)
                return 1
            if target.read_bytes() != out:
                print("COVERAGE_MOMENT FAIL committed report differs; run --write", file=sys.stderr)
                return 1
            a = report["audit"]
            print("COVERAGE_MOMENT PASS N=%d sets=%d m1=%d m2=%d uniform=%s gaps=%s" % (
                a["universe_size"], a["set_count"],
                a["moments"]["m1"], a["moments"]["m2"],
                a["uniform_cover"]["is_uniform"], a["gaps"]))
            return 0
    if not (args.selftest or args.poison):
        ap.error("provide --input, --root --write/--check, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
