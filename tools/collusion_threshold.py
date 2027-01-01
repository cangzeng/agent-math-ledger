#!/usr/bin/env python3
"""Coalition deterrence, fine coverage, and reporter dilution calculator.

Input JSON (`aml-collusion-audit/v1`):

  {
    "schema": "aml-collusion-audit/v1",
    "reward": 10.0,
    "members": [
      {"id": "m1", "cost": 0.5, "fine": 2.0},
      {"id": "m2", "cost": 1.0, "fine": 4.0},
      {"id": "m3", "cost": 1.5, "fine": 6.0}
    ],
    "audit_probability": 0.75,
    "reporting_volume": 12,
    "cost_per_audit": 4.0,
    "budget": 38.0,
    "dilution": {
      "staleness_probability": 0.5,
      "verification_cost": 0.2,
      "reporters": 4
    }
  }

All fields except schema/reward/members are optional.  The tool enumerates
nonempty coalitions (up to 16 members), computes the minimum audit probability
simultaneously blocking all coalitions, checks fine-coverage and budget
feasibility when given, and solves the symmetric reporter verification
equilibrium under equal-share dilution (Theorem 5.3 of the semantic-grounding
paper).  It is a read-only calculator with no ledger side effects.

Run:
  python tools/collusion_threshold.py --input case.json --json
  python tools/collusion_threshold.py --selftest
  python tools/collusion_threshold.py --poison
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

INPUT_SCHEMA = "aml-collusion-audit/v1"
REPORT_SCHEMA = "aml-collusion-audit-report/v1"
MAX_MEMBERS = 16
EPS = 1e-12


class CollusionError(ValueError):
    """Malformed collusion input (fail closed)."""


def _number(value, where, minimum=None, exclusive_min=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CollusionError("%s must be a number" % where)
    value = float(value)
    if not math.isfinite(value):
        raise CollusionError("%s must be finite" % where)
    if minimum is not None and value < minimum:
        raise CollusionError("%s must be >= %s" % (where, minimum))
    if exclusive_min is not None and value <= exclusive_min:
        raise CollusionError("%s must be > %s" % (where, exclusive_min))
    if maximum is not None and value > maximum:
        raise CollusionError("%s must be <= %s" % (where, maximum))
    return value


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise CollusionError("%s must be a non-empty string" % where)
    return value.strip()


def validate_document(doc):
    if not isinstance(doc, dict):
        raise CollusionError("document must be an object")
    if doc.get("schema") != INPUT_SCHEMA:
        raise CollusionError("schema must be %s" % INPUT_SCHEMA)
    reward = _number(doc.get("reward"), "reward", minimum=0.0)
    raw_members = doc.get("members")
    if not isinstance(raw_members, list) or not raw_members:
        raise CollusionError("members must be a non-empty list")
    if len(raw_members) > MAX_MEMBERS:
        raise CollusionError("members exceeds supported maximum of %d" % MAX_MEMBERS)
    seen = set()
    members = []
    shares_given = 0
    for i, item in enumerate(raw_members):
        where = "members[%d]" % i
        if not isinstance(item, dict):
            raise CollusionError("%s must be an object" % where)
        mid = _nonempty_str(item.get("id"), where + ".id")
        if mid in seen:
            raise CollusionError("duplicate member id: %s" % mid)
        seen.add(mid)
        cost = _number(item.get("cost"), where + ".cost", minimum=0.0)
        fine = _number(item.get("fine"), where + ".fine", minimum=0.0)
        share = None
        if "share" in item and item["share"] is not None:
            share = _number(item["share"], where + ".share", minimum=0.0)
            shares_given += 1
        members.append({"id": mid, "cost": cost, "fine": fine, "share": share})
    if shares_given not in (0, len(members)):
        raise CollusionError("share must be provided for every member or for none")
    if shares_given == len(members):
        total_share = sum(m["share"] for m in members)
        if abs(total_share - 1.0) > 1e-9:
            raise CollusionError("member shares must sum to 1")

    alpha = None
    if "audit_probability" in doc and doc["audit_probability"] is not None:
        alpha = _number(doc["audit_probability"], "audit_probability", exclusive_min=0.0, maximum=1.0)

    volume = doc.get("reporting_volume")
    cost_audit = doc.get("cost_per_audit")
    budget = doc.get("budget")
    if volume is not None:
        volume = _number(volume, "reporting_volume", exclusive_min=0.0)
    if cost_audit is not None:
        cost_audit = _number(cost_audit, "cost_per_audit", exclusive_min=0.0)
    if budget is not None:
        budget = _number(budget, "budget", minimum=0.0)
    if (volume is None) != (cost_audit is None):
        raise CollusionError("reporting_volume and cost_per_audit must be supplied together")
    if budget is not None and volume is None:
        raise CollusionError("budget requires reporting_volume and cost_per_audit")

    dilution = doc.get("dilution")
    if dilution is not None:
        if not isinstance(dilution, dict):
            raise CollusionError("dilution must be an object")
        p = _number(dilution.get("staleness_probability"), "dilution.staleness_probability", minimum=0.0, maximum=1.0)
        cv = _number(dilution.get("verification_cost"), "dilution.verification_cost", minimum=0.0)
        k = dilution.get("reporters")
        if isinstance(k, bool) or not isinstance(k, int) or k < 2:
            raise CollusionError("dilution.reporters must be an integer >= 2")
        reward_override = dilution.get("reward")
        if reward_override is not None:
            reward_override = _number(reward_override, "dilution.reward", minimum=0.0)
        mix = dilution.get("mix_probability")
        if mix is not None:
            mix = _number(mix, "dilution.mix_probability", minimum=0.0, maximum=1.0)
        dilution = {
            "staleness_probability": p,
            "verification_cost": cv,
            "reporters": k,
            "reward": reward_override,
            "mix_probability": mix,
        }

    return {
        "reward": reward,
        "members": members,
        "audit_probability": alpha,
        "reporting_volume": volume,
        "cost_per_audit": cost_audit,
        "budget": budget,
        "dilution": dilution,
    }


def equal_share_coefficient(k, rho):
    """F_k(rho) = E[1/(1 + X)] for k reporters with symmetric verification rho."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise CollusionError("k must be an integer >= 1")
    if rho < 0.0 or rho > 1.0 or not math.isfinite(rho):
        raise CollusionError("rho must be in [0, 1]")
    if k == 1 or abs(rho) <= EPS:
        return 1.0
    return (1.0 - (1.0 - rho) ** k) / (k * rho)


def _solve_mixed_rho(k, ratio):
    """Solve F_k(rho) = ratio for ratio in (1/k, 1)."""
    lo, hi = 1e-15, 1.0 - 1e-15
    for _ in range(120):
        mid = (lo + hi) / 2.0
        val = equal_share_coefficient(k, mid)
        if val > ratio:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def evaluate_dilution(dilution, base_reward):
    p = dilution["staleness_probability"]
    cv = dilution["verification_cost"]
    k = dilution["reporters"]
    reward = base_reward if dilution["reward"] is None else dilution["reward"]
    pr = p * reward
    out = {
        "staleness_probability": p,
        "reward": reward,
        "verification_cost": cv,
        "reporters": k,
        "expected_prior_reward": pr,
        "full_verification_exists": None,
        "equilibrium_regime": None,
        "equilibrium_verification_probability": None,
        "equilibrium_detection_probability": None,
        "equilibrium_verifying_count": None,
        "verification_count_upper_bound": None,
        "verification_count_lower_bound": None,
        "payoff_at_given_mix": None,
        "given_mix": dilution["mix_probability"],
    }
    if pr > 0.0 and cv > 0.0:
        out["full_verification_exists"] = k <= pr / cv + EPS
    elif cv == 0.0:
        out["full_verification_exists"] = True
    elif pr == 0.0:
        out["full_verification_exists"] = False

    if pr == 0.0 and cv == 0.0:
        out["equilibrium_regime"] = "indifferent_all"
        rho_star = None
    elif cv > 0.0 and pr <= cv:
        out["equilibrium_regime"] = "no_verification"
        rho_star = 0.0
    elif pr > 0.0 and pr / k >= cv:
        out["equilibrium_regime"] = "full_verification"
        rho_star = 1.0
    elif pr > 0.0 and cv < pr:
        out["equilibrium_regime"] = "mixed"
        rho_star = _solve_mixed_rho(k, cv / pr)
        if not (0.0 < rho_star < 1.0):
            raise CollusionError("internal error: mixed root outside (0,1)")
    else:
        # pr == 0 and cv == 0 handled above; pr == 0, cv > 0 covered by no_verification
        out["equilibrium_regime"] = "no_verification"
        rho_star = 0.0

    if rho_star is not None:
        out["equilibrium_verification_probability"] = rho_star
        out["equilibrium_detection_probability"] = 1.0 - (1.0 - rho_star) ** k
        out["equilibrium_verifying_count"] = k * rho_star
        if out["equilibrium_regime"] == "mixed":
            ratio = pr / cv
            out["verification_count_upper_bound"] = ratio
            out["verification_count_lower_bound"] = k * (ratio - 1.0) / (k - 1.0)
            if not (out["verification_count_lower_bound"] - 1e-9 <= k * rho_star <= ratio + 1e-9):
                raise CollusionError("internal error: dilution bound check failed")

    if dilution["mix_probability"] is not None:
        out["payoff_at_given_mix"] = pr * equal_share_coefficient(k, dilution["mix_probability"]) - cv
    return out


def evaluate(doc):
    data = validate_document(doc)
    R = data["reward"]
    members = data["members"]
    m = len(members)
    subset_count = (1 << m) - 1
    alpha_star = 0.0
    binding = []
    coalitions = []
    for mask in range(1, 1 << m):
        idxs = [i for i in range(m) if (mask >> i) & 1]
        cs = sum(members[i]["cost"] for i in idxs)
        ps = sum(members[i]["fine"] for i in idxs)
        ratio = (R - cs) / (ps + R) if R > cs else 0.0
        if ratio < -EPS or ratio >= 1.0 + EPS:
            raise CollusionError("internal error: coalition ratio out of range")
        ratio = max(0.0, ratio)
        entry = {
            "members": [members[i]["id"] for i in idxs],
            "total_cost": cs,
            "total_fine": ps,
            "threshold_ratio": ratio,
        }
        coalitions.append(entry)
        if ratio > alpha_star + EPS:
            alpha_star = ratio
            binding = [entry]
        elif abs(ratio - alpha_star) <= EPS and ratio > 0.0:
            binding.append(entry)

    report = {
        "schema": REPORT_SCHEMA,
        "member_count": m,
        "coalitions_evaluated": subset_count,
        "reward": R,
        "minimum_audit_probability": alpha_star,
        "binding_coalitions": [
            {"members": b["members"], "total_cost": b["total_cost"], "total_fine": b["total_fine"]}
            for b in binding
        ],
        "audit_probability": data["audit_probability"],
        "all_coalitions_blocked": None,
        "worst_coalition_net_payoff": None,
        "worst_coalition_members": None,
        "binding_min_total_fine_at_given_alpha": None,
        "per_member_condition_holds": None,
        "reporting_volume": data["reporting_volume"],
        "cost_per_audit": data["cost_per_audit"],
        "minimum_budget": None,
        "budget": data["budget"],
        "budget_feasible": None,
        "budget_supported_alpha": None,
        "dilution": None,
    }

    if data["reporting_volume"] is not None:
        ca_n = data["cost_per_audit"] * data["reporting_volume"]
        report["minimum_budget"] = ca_n * alpha_star
        if data["budget"] is not None:
            report["budget_feasible"] = data["budget"] + EPS >= report["minimum_budget"]
            report["budget_supported_alpha"] = min(1.0, data["budget"] / ca_n)

    alpha = data["audit_probability"]
    if alpha is not None:
        worst = None
        all_blocked = True
        for c in coalitions:
            net = (1.0 - alpha) * R - alpha * c["total_fine"] - c["total_cost"]
            if worst is None or net > worst[0]:
                worst = (net, c)
            if net > 1e-9:
                all_blocked = False
        report["all_coalitions_blocked"] = all_blocked
        report["worst_coalition_net_payoff"] = worst[0]
        report["worst_coalition_members"] = worst[1]["members"]
        binding_entry = binding[0] if binding else None
        if binding_entry is not None and alpha > 0.0:
            need = ((1.0 - alpha) * R - binding_entry["total_cost"]) / alpha
            report["binding_min_total_fine_at_given_alpha"] = max(0.0, need)
        if all(member["share"] is not None for member in members):
            # Per-member sufficient condition on the binding coalition, if it has shares.
            if binding_entry is not None:
                id_to_member = {member["id"]: member for member in members}
                cs_b = binding_entry["total_cost"]
                ok = True
                for mid in binding_entry["members"]:
                    member = id_to_member[mid]
                    rhs = member["share"] * ((1.0 - alpha) * R - cs_b)
                    if alpha * member["fine"] + 1e-9 < rhs:
                        ok = False
                report["per_member_condition_holds"] = ok

    if data["dilution"] is not None:
        report["dilution"] = evaluate_dilution(data["dilution"], R)

    return report


def run_selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    doc = {
        "schema": INPUT_SCHEMA,
        "reward": 10.0,
        "members": [
            {"id": "m1", "cost": 0.5, "fine": 2.0},
            {"id": "m2", "cost": 1.0, "fine": 4.0},
            {"id": "m3", "cost": 1.5, "fine": 6.0},
        ],
        "audit_probability": 19.0 / 24.0,
        "reporting_volume": 12.0,
        "cost_per_audit": 4.0,
        "budget": 38.0,
        "dilution": {
            "staleness_probability": 0.5,
            "verification_cost": 0.2,
            "reporters": 4,
        },
    }
    r = evaluate(doc)
    add("seven nonempty coalitions evaluated", r["coalitions_evaluated"] == 7)
    add("minimum audit probability is 19/24", abs(r["minimum_audit_probability"] - 19.0 / 24.0) < 1e-12)
    add("binding coalition is member m1", r["binding_coalitions"][0]["members"] == ["m1"])
    add("all coalitions blocked at 19/24", r["all_coalitions_blocked"] is True)
    add("minimum budget is 38", abs(r["minimum_budget"] - 38.0) < 1e-9)
    add("budget 38 is feasible", r["budget_feasible"] is True)

    doc_low = json.loads(json.dumps(doc))
    doc_low["budget"] = 37.0
    doc_low["audit_probability"] = 37.0 / 48.0
    r2 = evaluate(doc_low)
    add("budget 37 is below minimum", r2["budget_feasible"] is False)
    add("at probability 37/48 not all coalitions blocked", r2["all_coalitions_blocked"] is False)
    add("worst coalition at 37/48 is m1", r2["worst_coalition_members"] == ["m1"])
    add("m1 has positive net payoff at 37/48", r2["worst_coalition_net_payoff"] > 0.0)

    # Share neutrality of the reported coalition totals.
    doc_share_a = {
        "schema": INPUT_SCHEMA,
        "reward": 10.0,
        "members": [
            {"id": "a", "cost": 0.5, "fine": 2.0, "share": 0.9},
            {"id": "b", "cost": 1.0, "fine": 4.0, "share": 0.1},
        ],
        "audit_probability": 0.5,
    }
    doc_share_b = json.loads(json.dumps(doc_share_a))
    doc_share_b["members"][0]["share"] = 0.1
    doc_share_b["members"][1]["share"] = 0.9
    rs_a = evaluate(doc_share_a)
    rs_b = evaluate(doc_share_b)
    add("coalition threshold and worst payoff are share-neutral",
        abs(rs_a["minimum_audit_probability"] - rs_b["minimum_audit_probability"]) < 1e-12
        and abs(rs_a["worst_coalition_net_payoff"] - rs_b["worst_coalition_net_payoff"]) < 1e-12)
    add("share-neutral worst payoff at alpha 0.5 is 3.5", abs(rs_a["worst_coalition_net_payoff"] - 3.5) < 1e-12)
    add("per-member sufficient condition can be stricter than total",
        rs_a["per_member_condition_holds"] is False)

    # Dilution regimes.
    d_full = evaluate_dilution({"staleness_probability": 0.5, "verification_cost": 0.2,
                                "reporters": 4, "reward": None, "mix_probability": None}, 10.0)
    add("pR=5, cv=0.2, k=4 yields full verification", d_full["equilibrium_regime"] == "full_verification" and abs(d_full["equilibrium_verification_probability"] - 1.0) < 1e-12)
    add("full verification threshold holds (4 <= 25)", d_full["full_verification_exists"] is True)
    d_mixed = evaluate_dilution({"staleness_probability": 0.5, "verification_cost": 0.4,
                                 "reporters": 4, "reward": None, "mix_probability": None}, 1.0)
    # pR=0.5, cv=0.4, U=1.25, k=4 > 1.25 => mixed.
    add("pR=0.5, cv=0.4, k=4 yields mixed", d_mixed["equilibrium_regime"] == "mixed")
    add("mixed root satisfies F_k(rho)=cv/pR",
        abs(equal_share_coefficient(4, d_mixed["equilibrium_verification_probability"]) - 0.8) < 1e-8)
    add("mixed verification count obeys dilation bounds",
        d_mixed["verification_count_lower_bound"] - 1e-8 <= d_mixed["equilibrium_verifying_count"] <= d_mixed["verification_count_upper_bound"] + 1e-8)
    d_none = evaluate_dilution({"staleness_probability": 0.1, "verification_cost": 2.0,
                                "reporters": 4, "reward": None, "mix_probability": None}, 1.0)
    add("pR<=cv yields no verification", d_none["equilibrium_regime"] == "no_verification" and d_none["equilibrium_verification_probability"] == 0.0)
    add("equal-share coefficient decreases in rho", equal_share_coefficient(3, 0.2) > equal_share_coefficient(3, 0.8) > equal_share_coefficient(3, 1.0) - 1e-12)

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("COLLUSION_THRESHOLD SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except CollusionError:
        return True
    return False


def run_poison():
    base = {
        "schema": INPUT_SCHEMA,
        "reward": 1.0,
        "members": [{"id": "a", "cost": 0.0, "fine": 1.0}],
    }
    cases = []
    cases.append(("bad schema rejected", _expect_error(evaluate, {"schema": "x", "reward": 1, "members": []})))
    cases.append(("empty members rejected", _expect_error(evaluate, dict(base, members=[]))))
    cases.append(("negative reward rejected", _expect_error(evaluate, dict(base, reward=-1.0))))
    cases.append(("negative cost rejected", _expect_error(evaluate, dict(base, members=[{"id": "a", "cost": -0.1, "fine": 1.0}]))))
    cases.append(("negative fine rejected", _expect_error(evaluate, dict(base, members=[{"id": "a", "cost": 0.1, "fine": -1.0}]))))
    cases.append(("duplicate member rejected", _expect_error(evaluate, dict(base, members=[{"id": "a", "cost": 0.1, "fine": 1.0}, {"id": "a", "cost": 0.2, "fine": 1.0}]))))
    cases.append(("alpha > 1 rejected", _expect_error(evaluate, dict(base, audit_probability=1.2))))
    cases.append(("alpha == 0 rejected in check", _expect_error(evaluate, dict(base, audit_probability=0.0))))
    cases.append(("budget without volume rejected", _expect_error(evaluate, dict(base, budget=1.0))))
    cases.append(("dilution k<2 rejected", _expect_error(evaluate, dict(base, dilution={"staleness_probability": 0.5, "verification_cost": 0.1, "reporters": 1}))))
    cases.append(("dilution p>1 rejected", _expect_error(evaluate, dict(base, dilution={"staleness_probability": 1.5, "verification_cost": 0.1, "reporters": 2}))))
    cases.append(("shares that do not sum to 1 rejected", _expect_error(evaluate, dict(base, members=[{"id": "a", "cost": 0.0, "fine": 1.0, "share": 0.4}, {"id": "b", "cost": 0.0, "fine": 1.0, "share": 0.4}]))))

    # High-reward, zero-cost single member must not be silently declared blocked at zero audit.
    r = evaluate({
        "schema": INPUT_SCHEMA,
        "reward": 5.0,
        "members": [{"id": "a", "cost": 0.0, "fine": 1.0}],
        "audit_probability": 0.5,
    })
    cases.append(("binding threshold for high reward is 5/6", abs(r["minimum_audit_probability"] - 5.0 / 6.0) < 1e-12))
    cases.append(("alpha 0.5 below 5/6 leaves positive payoff", r["all_coalitions_blocked"] is False))

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("COLLUSION_THRESHOLD POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="path to aml-collusion-audit/v1 JSON")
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
            print("COLLUSION_THRESHOLD ERROR: %s" % exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print("COLLUSION_THRESHOLD alpha*=%s budget_min=%s budget_ok=%s all_blocked=%s" % (
                report["minimum_audit_probability"], report["minimum_budget"],
                report["budget_feasible"], report["all_coalitions_blocked"]))
        return 0
    if not (args.selftest or args.poison):
        ap.error("provide --input, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
