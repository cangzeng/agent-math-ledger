#!/usr/bin/env python3
"""Convergence-modulus stability audit (SG-15 transfer).

This tool audits a finite truncation family {P_L(n)} over binary values and
transfers the finitely checkable part of the hierarchy-lifting results:

  * minimum modulus from a declared pointwise bound g(n):
        m_min(n) is the least L <= g(n) such that P_L(n) = P_{L+1}(n) = ... = P_{g(n)} = P(n);
  * monotone collapse: on a pointwise monotone family with declared limit,
        the first hit of the limit is the minimum modulus;
  * non-monotone separation witness: the minimum modulus is one past the last
        departure from the limit, not the first arrival at it;
  * finite perturbation stability: if Q agrees with P after b(n), then
        m_Q(n) <= max{m_P(n), b(n)} (checked through the observed horizon);
  * jump-ladder arithmetic: a uniformly 0^(k)-decidable family has limit at
        Delta_0^(k+2) and modulus at 0^(k+1), i.e. one jump below the limit.

The tool is a finite checker.  A finite prefix alone never proves future
stabilization; exact minimum moduli are reported only when a declared bound
covers the observed stages, or when monotone collapse applies.  Otherwise the
report exposes the observed lower bound and marks exactness false.

Schema: aml-modulus-family/v1

  {
    "schema": "aml-modulus-family/v1",
    "family_id": "optional-name",
    "points": ["p0", "p1"],
    "stages": [{"p0": 1, "p1": 0}, ...],
    "limit": {"p0": 0, "p1": 0},              # optional, enables exact checks
    "declared_bound": {"p0": 4, "p1": 2},     # optional A-computable g(n)
    "base_oracle_level": 0,                   # optional k >= 0
    "perturbation": {                         # optional Theorem 5.3 check
      "other_stages": [{"p0": 1, "p1": 0}, ...],
      "agreement_bound": {"p0": 1, "p1": 0}
    }
  }

Run:
  python tools/modulus_stability_check.py --input family.json --json
  python tools/modulus_stability_check.py --selftest
  python tools/modulus_stability_check.py --poison
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCHEMA = "aml-modulus-family/v1"
REPORT_SCHEMA = "aml-modulus-stability-audit/v1"


class ModulusError(ValueError):
    """Malformed or inconsistent modulus-family input (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ModulusError("%s must be a non-empty string" % where)
    return value.strip()


def _binary(value, where):
    if isinstance(value, bool) or value not in (0, 1):
        raise ModulusError("%s must be binary 0/1" % where)
    return int(value)


def _nonneg_int(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ModulusError("%s must be a non-negative integer" % where)
    return value


def _point_map(raw, points, kind, where):
    if not isinstance(raw, dict):
        raise ModulusError("%s must be an object" % where)
    if set(raw) != set(points):
        missing = sorted(set(points) - set(raw))
        extra = sorted(set(raw) - set(points))
        raise ModulusError("%s key mismatch missing=%s extra=%s" % (where, missing, extra))
    out = {}
    for p in points:
        if kind == "binary":
            out[p] = _binary(raw[p], "%s[%s]" % (where, p))
        else:
            out[p] = _nonneg_int(raw[p], "%s[%s]" % (where, p))
    return out


def _validate_stages(raw, points, where):
    if not isinstance(raw, list) or not raw:
        raise ModulusError("%s must be a non-empty list" % where)
    out = []
    for i, row in enumerate(raw):
        out.append(_point_map(row, points, "binary", "%s[%d]" % (where, i)))
    return out


def _direction(seq):
    seen_up = False
    seen_down = False
    for a, b in zip(seq, seq[1:]):
        if a < b:
            seen_up = True
        elif a > b:
            seen_down = True
    if seen_up and seen_down:
        return "non_monotone"
    if seen_up:
        return "nondecreasing"
    if seen_down:
        return "nonincreasing"
    return "constant"


def _first_index(seq, value):
    for i, v in enumerate(seq):
        if v == value:
            return i
    return None


def _last_deviation(seq, limit_value):
    last = -1
    for i, v in enumerate(seq):
        if v != limit_value:
            last = i
    return last


def _analyze_perturbation(base_doc, base_report, points, p_stages, p_limit, p_bound, p_exact):
    pert = base_doc.get("perturbation")
    if pert is None:
        return None
    if not isinstance(pert, dict):
        raise ModulusError("perturbation must be an object")
    if set(pert) - {"other_stages", "agreement_bound"}:
        raise ModulusError("perturbation has unknown keys")
    if "other_stages" not in pert or "agreement_bound" not in pert:
        raise ModulusError("perturbation requires other_stages and agreement_bound")
    if p_limit is None or p_bound is None:
        raise ModulusError("perturbation check requires limit and declared_bound on the base family")
    if not all(p_exact.values()):
        raise ModulusError("perturbation check requires exact base moduli")
    q_stages = _validate_stages(pert["other_stages"], points, "perturbation.other_stages")
    bmap = _point_map(pert["agreement_bound"], points, "int", "perturbation.agreement_bound")
    horizon = min(len(p_stages) - 1, len(q_stages) - 1)
    rows = []
    all_hold = True
    for p in points:
        pseq = [row[p] for row in p_stages]
        qseq = [row[p] for row in q_stages]
        m_p = base_report["points"][p]["minimum_modulus"]
        b = bmap[p]
        required_horizon = max(m_p, b)
        covered = horizon >= required_horizon and horizon >= b
        agreement_ok = True
        if covered:
            for L in range(b, horizon + 1):
                if pseq[L] != qseq[L]:
                    agreement_ok = False
                    break
        last_change_q = -1
        for L in range(horizon):
            if qseq[L] != qseq[L + 1]:
                last_change_q = L
        m_q_observed = last_change_q + 1 if last_change_q >= 0 else 0
        bound_holds = covered and agreement_ok and m_q_observed <= max(m_p, b)
        # Also check equality after b on the full common horizon.
        all_hold = all_hold and bound_holds
        rows.append({
            "point": p,
            "agreement_bound": b,
            "max_bound": max(m_p, b),
            "required_horizon": required_horizon,
            "horizon_covered": covered,
            "agreement_holds_on_horizon": agreement_ok,
            "observed_last_change_q": last_change_q,
            "observed_modulus_q": m_q_observed,
            "bound_holds": bound_holds,
        })
    return {
        "checked_points": len(points),
        "horizon": horizon,
        "all_bounds_hold": all_hold,
        "rows": rows,
    }


def audit_family(doc):
    if not isinstance(doc, dict):
        raise ModulusError("document must be an object")
    if doc.get("schema") != SCHEMA:
        raise ModulusError("schema must be %s" % SCHEMA)
    allowed = {"schema", "family_id", "points", "stages", "limit", "declared_bound",
               "base_oracle_level", "perturbation"}
    if set(doc) - allowed:
        raise ModulusError("unknown keys: %s" % sorted(set(doc) - allowed))
    family_id = doc.get("family_id", "")
    if not isinstance(family_id, str):
        raise ModulusError("family_id must be a string")
    raw_points = doc.get("points")
    if not isinstance(raw_points, list) or not raw_points:
        raise ModulusError("points must be a non-empty list")
    points = []
    seen = set()
    for i, p in enumerate(raw_points):
        s = _nonempty_str(p, "points[%d]" % i)
        if s in seen:
            raise ModulusError("duplicate point: %s" % s)
        seen.add(s)
        points.append(s)
    stages = _validate_stages(doc.get("stages"), points, "stages")
    limit = None
    if "limit" in doc and doc["limit"] is not None:
        limit = _point_map(doc["limit"], points, "binary", "limit")
    bound = None
    if "declared_bound" in doc and doc["declared_bound"] is not None:
        bound = _point_map(doc["declared_bound"], points, "int", "declared_bound")
    jump_k = None
    if "base_oracle_level" in doc and doc["base_oracle_level"] is not None:
        jump_k = _nonneg_int(doc["base_oracle_level"], "base_oracle_level")

    T = len(stages) - 1
    dirs = {}
    per_point = {}
    bound_exact = {}
    monotone_exact = {}
    exact_values = {}
    for p in points:
        seq = [row[p] for row in stages]
        direction = _direction(seq)
        dirs[p] = direction
        last_change = -1
        for L in range(T):
            if seq[L] != seq[L + 1]:
                last_change = L
        observed_tail = seq[-1]
        entry = {
            "sequence_length": len(seq),
            "direction": direction,
            "observed_tail_value": observed_tail,
            "observed_last_change": last_change,
            "observed_modulus_if_constant_here": last_change + 1 if last_change >= 0 else 0,
            "limit": None if limit is None else limit[p],
            "limit_consistent": None,
            "declared_bound": None if bound is None else bound[p],
            "bound_covered": None,
            "bound_collapse_exact": None,
            "monotone_collapse_exact": None,
            "minimum_modulus": None,
            "exact": False,
            "status": "finite_prefix_only",
        }
        if limit is not None:
            lim = limit[p]
            last_dev = _last_deviation(seq, lim)
            entry["observed_last_deviation_from_limit"] = last_dev
            entry["observed_modulus_lower_bound"] = last_dev + 1 if last_dev >= 0 else 0
            entry["tail_matches_limit"] = observed_tail == lim
            entry["limit_consistent"] = observed_tail == lim
        # bounded collapse
        if limit is not None and bound is not None:
            g = bound[p]
            covered = g <= T
            at_g = covered and seq[g] == limit[p]
            entry["bound_covered"] = covered
            entry["value_at_bound_matches_limit"] = at_g
            if covered and at_g and entry["limit_consistent"]:
                m = entry["observed_modulus_lower_bound"]
                if m > g:
                    raise ModulusError("internal bound-collapse inconsistency at %s" % p)
                bound_exact[p] = m
                entry["bound_collapse_exact"] = m
            else:
                entry["bound_collapse_exact"] = None
                entry["status"] = "bound_premise_or_coverage_failed"
        elif bound is not None:
            entry["bound_covered"] = bound[p] <= T
        # monotone collapse
        uniform_monotone = False  # decided after loop; placeholder overwritten below
        entry["_seq"] = seq
        per_point[p] = entry

    # determine family-wide uniform direction
    changed = [d for d in dirs.values() if d != "constant"]
    if not changed:
        uniform_direction = "constant"
        uniform_monotone = True
    elif all(d == changed[0] for d in changed) and changed[0] in ("nondecreasing", "nonincreasing"):
        uniform_direction = changed[0]
        uniform_monotone = True
    else:
        uniform_direction = "mixed"
        uniform_monotone = False

    for p in points:
        entry = per_point[p]
        seq = entry.pop("_seq")
        if limit is not None and uniform_monotone:
            lim = limit[p]
            m = None
            reason = None
            if uniform_direction == "nondecreasing":
                if lim == 0:
                    if any(v == 1 for v in seq):
                        reason = "limit_inconsistent_with_monotonicity"
                    else:
                        m = 0
                else:
                    idx = _first_index(seq, 1)
                    if idx is None:
                        reason = "limit_not_reached_within_horizon"
                    else:
                        if any(v == 0 for v in seq[idx:]):
                            reason = "monotonicity_violation"
                        else:
                            m = idx
            elif uniform_direction == "nonincreasing":
                if lim == 1:
                    if any(v == 0 for v in seq):
                        reason = "limit_inconsistent_with_monotonicity"
                    else:
                        m = 0
                else:
                    idx = _first_index(seq, 0)
                    if idx is None:
                        reason = "limit_not_reached_within_horizon"
                    else:
                        if any(v == 1 for v in seq[idx:]):
                            reason = "monotonicity_violation"
                        else:
                            m = idx
            else:  # constant
                if seq and all(v == lim for v in seq):
                    m = 0
                else:
                    reason = "constant_sequence_disagrees_with_limit"
            if m is not None:
                monotone_exact[p] = m
                entry["monotone_collapse_exact"] = m
            else:
                entry["monotone_collapse_exact"] = None
                entry["monotone_collapse_note"] = reason
        # combine
        vals = []
        if p in bound_exact:
            vals.append(("bound", bound_exact[p]))
        if p in monotone_exact:
            vals.append(("monotone", monotone_exact[p]))
        if len(vals) > 1 and vals[0][1] != vals[1][1]:
            raise ModulusError("bound and monotone collapse disagree on %s" % p)
        if vals:
            m = vals[0][1]
            exact_values[p] = m
            entry["minimum_modulus"] = m
            entry["exact"] = True
            entry["exact_source"] = vals[0][0]
            entry["status"] = "exact_" + vals[0][0]
        else:
            if limit is not None and not entry.get("limit_consistent", False):
                entry["status"] = "limit_inconsistent"
            elif bound is not None and not entry.get("bound_covered", False):
                entry["status"] = "bound_not_covered_by_horizon"
            elif limit is not None and bound is not None:
                entry["status"] = "bound_premise_or_coverage_failed"
            elif limit is None:
                entry["status"] = "no_declared_limit"
            else:
                entry["status"] = "observed_prefix_only"

    # non-monotone separation flags: last departure occurs after first arrival
    sep_points = []
    for p in points:
        if limit is None:
            continue
        seq = [row[p] for row in stages]
        lim = limit[p]
        first = _first_index(seq, lim)
        last_dev = _last_deviation(seq, lim)
        if first is not None and last_dev > first:
            sep_points.append(p)

    report = {
        "schema": REPORT_SCHEMA,
        "family_id": family_id,
        "point_count": len(points),
        "stage_count": len(stages),
        "horizon": T,
        "uniform_direction": uniform_direction,
        "uniform_monotone": uniform_monotone,
        "jump_ladder": None,
        "points": per_point,
        "summary": {
            "exact_points": len(exact_values),
            "all_points_exact": len(exact_values) == len(points),
            "bounded_collapse_points": len(bound_exact),
            "monotone_collapse_points": len(monotone_exact),
            "nonmonotone_departure_after_first_hit": len(sep_points),
            "nonmonotone_separation_points": sep_points,
            "all_limits_tail_consistent": all(
                per_point[p]["limit_consistent"] is not False for p in points
            ),
        },
        "minimum_moduli": exact_values if len(exact_values) == len(points) else None,
    }
    if jump_k is not None:
        report["jump_ladder"] = {
            "base_oracle_level": jump_k,
            "limit_arithmetical_level": jump_k + 2,
            "modulus_oracle_level": jump_k + 1,
            "one_jump_below_limit": (jump_k + 2) == (jump_k + 1) + 1,
        }
    if "perturbation" in doc and doc.get("perturbation") is not None:
        report["perturbation"] = _analyze_perturbation(
            doc, report, points, stages, limit, bound, exact_values
        )
    return report


def run_selftest():
    cases = []

    def add(name, cond):
        cases.append((name, bool(cond)))

    # 1. bounded collapse, non-monotone: 1,1,0,0 with bound 4 -> m=2
    doc = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 1}, {"p": 1}, {"p": 0}, {"p": 0}],
        "limit": {"p": 0},
        "declared_bound": {"p": 3},
    }
    r = audit_family(doc)
    add("bounded collapse gives m=2 for 1,1,0,0", r["minimum_moduli"] == {"p": 2})
    add("bounded collapse marks exact", r["points"]["p"]["status"] == "exact_bound")

    # 2. non-monotone separation: first hit at 0 but last departure at 3 -> m=4
    doc2 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [0, 0, 0, 1, 0, 0]],
        "limit": {"p": 0},
        "declared_bound": {"p": 5},
    }
    r2 = audit_family(doc2)
    add("non-monotone modulus is one past last departure", r2["minimum_moduli"] == {"p": 4})
    add("first hit precedes last departure", r2["summary"]["nonmonotone_departure_after_first_hit"] == 1)
    add("non-monotone family not uniformly monotone", r2["uniform_monotone"] is False)

    # 3. monotone nondecreasing: 0,0,1,1 limit 1 -> m=2 without bound
    doc3 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [0, 0, 1, 1]],
        "limit": {"p": 1},
    }
    r3 = audit_family(doc3)
    add("monotone nondecreasing first hit", r3["minimum_moduli"] == {"p": 2})
    add("monotone collapse exact source", r3["points"]["p"]["exact_source"] == "monotone")

    # 4. monotone nonincreasing: 1,1,1,0,0 limit 0 -> m=3
    doc4 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [1, 1, 1, 0, 0]],
        "limit": {"p": 0},
    }
    r4 = audit_family(doc4)
    add("monotone nonincreasing first hit", r4["minimum_moduli"] == {"p": 3})

    # 5. monotone limit 0 with value 1 impossible
    doc5 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 0}, {"p": 1}, {"p": 1}],
        "limit": {"p": 0},
    }
    r5 = audit_family(doc5)
    add("monotone limit 0 inconsistency detected", r5["minimum_moduli"] is None and
        r5["points"]["p"]["status"] == "limit_inconsistent")

    # 6. bound too small: sequence reaches 1 at bound index, limit 0 -> premise fails
    doc6 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 1}, {"p": 1}, {"p": 0}, {"p": 0}],
        "limit": {"p": 0},
        "declared_bound": {"p": 1},
    }
    r6 = audit_family(doc6)
    add("bound below last deviation fails closed", r6["points"]["p"]["bound_collapse_exact"] is None and
        r6["points"]["p"]["status"] != "exact_bound")

    # 7. bound beyond horizon -> not covered
    doc7 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 0}, {"p": 1}, {"p": 0}],
        "limit": {"p": 0},
        "declared_bound": {"p": 5},
    }
    r7 = audit_family(doc7)
    add("bound beyond horizon not exact", r7["points"]["p"]["status"] == "bound_not_covered_by_horizon")

    # 8. no limit -> no exact claim
    doc8 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 0}, {"p": 0}],
    }
    r8 = audit_family(doc8)
    add("finite prefix without limit not exact", r8["minimum_moduli"] is None and not r8["summary"]["all_points_exact"])

    # 9. limit mismatch at tail
    doc9 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 0}, {"p": 1}],
        "limit": {"p": 0},
    }
    r9 = audit_family(doc9)
    add("tail mismatch sets limit_consistent false", r9["points"]["p"]["limit_consistent"] is False)

    # 10. jump ladder arithmetic
    for k in (0, 1, 3):
        rk = audit_family({
            "schema": SCHEMA,
            "points": ["p"],
            "stages": [{"p": 0}],
            "base_oracle_level": k,
        })
        add("jump ladder k=%d" % k,
            rk["jump_ladder"]["limit_arithmetical_level"] == k + 2 and
            rk["jump_ladder"]["modulus_oracle_level"] == k + 1 and
            rk["jump_ladder"]["one_jump_below_limit"])

    # 11. finite perturbation stability: mP=2, b=1, Q=[0,1,0,0] -> mQ=2 <= 2
    docp = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [1, 1, 0, 0]],
        "limit": {"p": 0},
        "declared_bound": {"p": 4},
        "perturbation": {
            "other_stages": [{"p": v} for v in [0, 1, 0, 0]],
            "agreement_bound": {"p": 1},
        },
    }
    rp = audit_family(docp)
    add("perturbation bound holds", rp["perturbation"]["all_bounds_hold"] is True and
        rp["perturbation"]["rows"][0]["observed_modulus_q"] <= 2)

    # 12. perturbation with larger b=3: Q=[0,0,1,0,0], agree from 3, mQ=3 <= max(2,3)
    docp2 = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [1, 1, 0, 0, 0]],
        "limit": {"p": 0},
        "declared_bound": {"p": 4},
        "perturbation": {
            "other_stages": [{"p": v} for v in [0, 0, 1, 0, 0]],
            "agreement_bound": {"p": 3},
        },
    }
    rp2 = audit_family(docp2)
    add("perturbation max bound handles late flip", rp2["perturbation"]["all_bounds_hold"] is True and
        rp2["perturbation"]["rows"][0]["observed_modulus_q"] == 3)

    # 13. constant family monotone collapse m=0
    rconst = audit_family({
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 1}, {"p": 1}],
        "limit": {"p": 1},
    })
    add("constant family collapse m=0", rconst["minimum_moduli"] == {"p": 0})

    # 14. multiple points summary
    rmulti = audit_family({
        "schema": SCHEMA,
        "points": ["a", "b"],
        "stages": [{"a": 0, "b": 1}, {"a": 1, "b": 0}, {"a": 1, "b": 0}],
        "limit": {"a": 1, "b": 0},
        "declared_bound": {"a": 2, "b": 2},
    })
    add("multi point exact moduli", rmulti["minimum_moduli"] == {"a": 1, "b": 1} and
        rmulti["summary"]["all_points_exact"] is True)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("MODULUS_STABILITY SELFTEST %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_reject(name, fn, cases):
    try:
        fn()
    except ModulusError:
        cases.append((name, True))
        return
    cases.append((name, False))


def run_poison():
    cases = []
    base = {
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": 0}, {"p": 0}],
    }

    def clone():
        return json.loads(json.dumps(base))

    _expect_reject("wrong schema rejected", lambda: audit_family({**clone(), "schema": "x"}), cases)
    _expect_reject("duplicate point rejected", lambda: audit_family({**clone(), "points": ["p", "p"]}), cases)
    _expect_reject("missing point in stage rejected", lambda: audit_family({**clone(), "stages": [{"q": 0}]}), cases)
    _expect_reject("extra key in stage rejected", lambda: audit_family({**clone(), "stages": [{"p": 0, "x": 0}]}), cases)
    _expect_reject("non-binary value rejected", lambda: audit_family({**clone(), "stages": [{"p": 2}]}), cases)
    _expect_reject("bool value rejected", lambda: audit_family({**clone(), "stages": [{"p": True}]}), cases)
    _expect_reject("negative bound rejected", lambda: audit_family({
        **clone(), "limit": {"p": 0}, "declared_bound": {"p": -1}}), cases)
    _expect_reject("missing limit key rejected", lambda: audit_family({
        **clone(), "limit": {"q": 0}}), cases)
    _expect_reject("empty stages rejected", lambda: audit_family({**clone(), "stages": []}), cases)
    _expect_reject("perturbation without base bound rejected", lambda: audit_family({
        "schema": SCHEMA, "points": ["p"], "stages": [{"p": 0}, {"p": 0}],
        "perturbation": {"other_stages": [{"p": 0}, {"p": 0}], "agreement_bound": {"p": 0}},
    }), cases)

    # Perturbation that disagrees after the agreement bound must be reported false.
    bad_pert = audit_family({
        "schema": SCHEMA,
        "points": ["p"],
        "stages": [{"p": v} for v in [1, 1, 0, 0]],
        "limit": {"p": 0},
        "declared_bound": {"p": 4},
        "perturbation": {
            "other_stages": [{"p": v} for v in [1, 1, 0, 1]],
            "agreement_bound": {"p": 1},
        },
    })
    cases.append(("perturbation disagreement after b detected", bad_pert["perturbation"]["all_bounds_hold"] is False))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("MODULUS_STABILITY POISON %s %d/%d" % (
        "OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-modulus-family/v1 JSON")
    ap.add_argument("--require-ok", action="store_true",
                    help="exit nonzero unless all exactness, limit and perturbation checks pass")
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
            report = audit_family(doc)
        except (OSError, ValueError) as exc:
            print("MODULUS_STABILITY ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("MODULUS_STABILITY %s exact=%s/%s" % (
                report["family_id"] or "-",
                report["summary"]["exact_points"], report["point_count"]))
        if args.require_ok:
            ok = (report["summary"]["all_points_exact"] and
                  report["summary"]["all_limits_tail_consistent"] and
                  (report.get("perturbation") is None or
                   report["perturbation"]["all_bounds_hold"]))
            if not ok:
                print("MODULUS_STABILITY REQUIRE_OK FAILED", file=sys.stderr)
                return 1
        return rc
    if not (args.selftest or args.poison):
        ap.error("provide --input or --selftest/--poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
