#!/usr/bin/env python3
"""Trust-surface five-tuple certificate checker (SG16).

A trust-surface certificate embeds:

  "trust_surface": {
    "schema": "aml-trust-surface/v1",
    "components": {
      "hash_function":            {"pin": "...", "weight": 1.0},
      "verification_kernel":      {"pin": "...", "weight": 1.0},
      "firmware_toolchain_bootstrap": {"pin": "...", "weight": 1.0},
      "statement_encoding":       {"pin": "...", "weight": 1.0},
      "axiom_set":                {"pin": "...", "weight": 1.0}
    },
    "claimed_weight": 5.0
  }

The five component keys are mandatory and closed: no subset of four is a trust
surface, and extra components are rejected.  Optional per-component fields are
`defect_probability` (in (0, 1]) and `sharing_ratio` (in [0, 1]).

The certificate may include an `overlap_audit` block:

  "overlap_audit": {
    "kernels": [
      {"id": "k1", "p": 0.9, "rho": 0.5, "w": 1.2},
      {"id": "k2", "p": 0.9, "rho": 0.5, "w": 1.2}
    ],
    "epsilon": 0.01
  }

For each kernel, p is the marginal defect probability, rho the sharing ratio,
and w the weighting used for the truncated weighted upper bound q_i=min(1,w_i p_i).
The tool checks:

  * exact nested-shock overlap, product lower bound, smallest-marginal upper bound;
  * the equal-shared-probability unconditional product value when applicable;
  * truncation validity: all w_i >= 1 is required for an upper bound, and a
    weight below 1 that reverses the inequality is reported explicitly;
  * optional relative weight perturbation epsilon and optional w_prime values,
    checking the N*epsilon Lipschitz bound.

The tool is read-only and advisory.  It does not edit certificate files or any
repository state.

Run:
  python tools/trust_surface_check.py --check-cert data/trust-surface-certificate.json
  python tools/trust_surface_check.py --root . --check
  python tools/trust_surface_check.py --selftest
  python tools/trust_surface_check.py --poison
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

CERT_SCHEMA = "aml-certificate-trust-surface/v1"
SURFACE_SCHEMA = "aml-trust-surface/v1"
REPORT_SCHEMA = "aml-trust-surface-report/v1"
DEFAULT_CERT_REL = "data/trust-surface-certificate.json"
COMPONENTS = (
    "hash_function",
    "verification_kernel",
    "firmware_toolchain_bootstrap",
    "statement_encoding",
    "axiom_set",
)
TOL = 1e-9


class TrustSurfaceError(ValueError):
    """Malformed or invalid trust-surface certificate (fail closed)."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise TrustSurfaceError("%s must be a non-empty string" % where)
    return value.strip()


def _number(value, where, minimum=None, exclusive_min=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TrustSurfaceError("%s must be a number" % where)
    value = float(value)
    if not math.isfinite(value):
        raise TrustSurfaceError("%s must be finite" % where)
    if minimum is not None and value < minimum:
        raise TrustSurfaceError("%s must be >= %s" % (where, minimum))
    if exclusive_min is not None and value <= exclusive_min:
        raise TrustSurfaceError("%s must be > %s" % (where, exclusive_min))
    if maximum is not None and value > maximum:
        raise TrustSurfaceError("%s must be <= %s" % (where, maximum))
    return value


def validate_surface(surface):
    if not isinstance(surface, dict):
        raise TrustSurfaceError("trust_surface must be an object")
    if surface.get("schema") != SURFACE_SCHEMA:
        raise TrustSurfaceError("trust_surface.schema must be %s" % SURFACE_SCHEMA)
    comps = surface.get("components")
    if not isinstance(comps, dict):
        raise TrustSurfaceError("trust_surface.components must be an object")
    present = set(comps)
    expected = set(COMPONENTS)
    missing = sorted(expected - present)
    extra = sorted(present - expected)
    if missing:
        raise TrustSurfaceError("trust_surface missing components: %s" % ",".join(missing))
    if extra:
        raise TrustSurfaceError("trust_surface has extra components: %s" % ",".join(extra))
    normalized = {}
    for name in COMPONENTS:
        item = comps[name]
        where = "trust_surface.components.%s" % name
        if not isinstance(item, dict):
            raise TrustSurfaceError("%s must be an object" % where)
        pin = _nonempty_str(item.get("pin"), where + ".pin")
        weight = _number(item.get("weight", 1.0), where + ".weight", exclusive_min=0.0)
        out = {"pin": pin, "weight": weight}
        if "defect_probability" in item and item["defect_probability"] is not None:
            out["defect_probability"] = _number(
                item["defect_probability"], where + ".defect_probability",
                exclusive_min=0.0, maximum=1.0,
            )
        if "sharing_ratio" in item and item["sharing_ratio"] is not None:
            out["sharing_ratio"] = _number(
                item["sharing_ratio"], where + ".sharing_ratio",
                minimum=0.0, maximum=1.0,
            )
        normalized[name] = out
    weight_sum = sum(normalized[name]["weight"] for name in COMPONENTS)
    claimed = surface.get("claimed_weight")
    if claimed is not None:
        claimed = _number(claimed, "trust_surface.claimed_weight", exclusive_min=0.0)
        if abs(claimed - weight_sum) > TOL:
            raise TrustSurfaceError(
                "trust_surface.claimed_weight %.12g differs from weight sum %.12g" % (claimed, weight_sum)
            )
    return normalized, weight_sum, claimed


def validate_overlap(overlap):
    if not isinstance(overlap, dict):
        raise TrustSurfaceError("overlap_audit must be an object")
    raw = overlap.get("kernels")
    if not isinstance(raw, list) or len(raw) < 2:
        raise TrustSurfaceError("overlap_audit.kernels must contain at least 2 kernels")
    seen = set()
    kernels = []
    w_prime_present = 0
    for i, item in enumerate(raw):
        where = "overlap_audit.kernels[%d]" % i
        if not isinstance(item, dict):
            raise TrustSurfaceError("%s must be an object" % where)
        kid = _nonempty_str(item.get("id"), where + ".id")
        if kid in seen:
            raise TrustSurfaceError("duplicate kernel id: %s" % kid)
        seen.add(kid)
        p = _number(item.get("p"), where + ".p", exclusive_min=0.0, maximum=1.0)
        rho = _number(item.get("rho"), where + ".rho", minimum=0.0, maximum=1.0)
        w = _number(item.get("w", 1.0), where + ".w", exclusive_min=0.0)
        entry = {"id": kid, "p": p, "rho": rho, "w": w}
        if "w_prime" in item and item["w_prime"] is not None:
            entry["w_prime"] = _number(item["w_prime"], where + ".w_prime", exclusive_min=0.0)
            w_prime_present += 1
        if "p_prime" in item or "rho_prime" in item:
            raise TrustSurfaceError("%s has unsupported perturbation field" % where)
        kernels.append(entry)
    if w_prime_present not in (0, len(kernels)):
        raise TrustSurfaceError("w_prime must be supplied for all kernels or none")
    epsilon = overlap.get("epsilon")
    if epsilon is not None:
        epsilon = _number(epsilon, "overlap_audit.epsilon", minimum=0.0, exclusive_min=None)
        if epsilon >= 1.0:
            raise TrustSurfaceError("overlap_audit.epsilon must be < 1")
    if w_prime_present and epsilon is None:
        raise TrustSurfaceError("w_prime values require overlap_audit.epsilon")
    return kernels, epsilon


def nested_overlap(p, rho):
    """Exact nested-shock overlap for p in (0,1]^N and rho in [0,1]^N."""
    if len(p) != len(rho) or len(p) < 1:
        raise TrustSurfaceError("p and rho must have equal positive length")
    a_list = []
    c_list = []
    for i, (pi, rhoi) in enumerate(zip(p, rho)):
        if not (0.0 < pi <= 1.0) or not (0.0 <= rhoi <= 1.0):
            raise TrustSurfaceError("kernel %d has p or rho outside range" % i)
        ai = rhoi * pi
        if ai >= 1.0 - 1e-15:
            ai = 1.0
            bi = 0.0
            ci = 0.0
        else:
            bi = max(0.0, pi - ai)
            ci = bi / (1.0 - ai)
        a_list.append(ai)
        c_list.append(ci)
    order = sorted(range(len(a_list)), key=lambda i: (a_list[i], i))
    a_sorted = [a_list[i] for i in order]
    c_sorted = [c_list[i] for i in order]
    n = len(a_sorted)
    total = a_sorted[0]
    prod_c = 1.0
    for k in range(n - 1):
        prod_c *= c_sorted[k]
        total += (a_sorted[k + 1] - a_sorted[k]) * prod_c
    prod_c *= c_sorted[-1]
    total += (1.0 - a_sorted[-1]) * prod_c
    if total < -TOL or total > 1.0 + TOL:
        raise TrustSurfaceError("computed overlap outside [0,1]: %r" % total)
    return min(1.0, max(0.0, total))


def analyze_overlap(kernels, epsilon):
    ps = [k["p"] for k in kernels]
    rhos = [k["rho"] for k in kernels]
    ws = [k["w"] for k in kernels]
    n = len(kernels)
    exact = nested_overlap(ps, rhos)
    product_lb = 1.0
    for p in ps:
        product_lb *= p
    min_ub = min(ps)
    bounds_ok = product_lb - TOL <= exact <= min_ub + TOL
    if not bounds_ok:
        raise TrustSurfaceError(
            "internal error: exact overlap %.12g outside [%.12g, %.12g]" % (exact, product_lb, min_ub)
        )
    a_vals = [rho * p for rho, p in zip(rhos, ps)]
    equal_shared = max(a_vals) - min(a_vals) <= 1e-12
    unconditional = None
    strict_below = None
    if equal_shared:
        a = a_vals[0]
        b_vals = [p - a for p in ps]
        prod_b = 1.0
        for b in b_vals:
            prod_b *= b
        unconditional = a + prod_b
        if 0.0 < a < 1.0 and all(b > 0.0 for b in b_vals):
            strict_below = unconditional < exact - TOL
        else:
            strict_below = None

    q = [min(1.0, w * p) for w, p in zip(ws, ps)]
    truncated_exact = nested_overlap(q, rhos)
    coordinatewise_ge = all(qi + TOL >= pi for qi, pi in zip(q, ps))
    all_weights_ge_one = all(w >= 1.0 - TOL for w in ws)
    valid_upper = all_weights_ge_one and truncated_exact + TOL >= exact
    counterexample = truncated_exact < exact - TOL

    out = {
        "kernel_count": n,
        "kernel_ids": [k["id"] for k in kernels],
        "exact_overlap": exact,
        "product_lower_bound": product_lb,
        "smallest_marginal_upper_bound": min_ub,
        "bounds_ok": bounds_ok,
        "equal_shared_probability": equal_shared,
        "unconditional_product_value": unconditional,
        "unconditional_product_strictly_below_exact": strict_below,
        "weights": ws,
        "truncated_inputs": q,
        "truncated_exact_overlap": truncated_exact,
        "coordinatewise_q_ge_p": coordinatewise_ge,
        "all_weights_ge_one": all_weights_ge_one,
        "valid_upper_bound": valid_upper,
        "counterexample_observed": counterexample,
        "epsilon": epsilon,
        "lipschitz_bound": None,
        "perturbed_truncated_overlap": None,
        "perturbed_actual_change": None,
        "lipschitz_holds": None,
    }

    if epsilon is not None:
        out["lipschitz_bound"] = n * epsilon
        if all("w_prime" in k for k in kernels):
            for k in kernels:
                lo = (1.0 - epsilon) * k["w"]
                hi = (1.0 + epsilon) * k["w"]
                if k["w_prime"] < lo - 1e-12 or k["w_prime"] > hi + 1e-12:
                    raise TrustSurfaceError(
                        "kernel %s w_prime=%r outside relative perturbation [%r, %r]"
                        % (k["id"], k["w_prime"], lo, hi)
                    )
            q_prime = [min(1.0, k["w_prime"] * k["p"]) for k in kernels]
            perturbed = nested_overlap(q_prime, rhos)
            delta = abs(perturbed - truncated_exact)
            out["perturbed_truncated_overlap"] = perturbed
            out["perturbed_actual_change"] = delta
            out["lipschitz_holds"] = delta <= n * epsilon + 1e-8
    return out


def build_report(doc):
    if not isinstance(doc, dict):
        raise TrustSurfaceError("certificate document must be an object")
    if doc.get("schema") != CERT_SCHEMA:
        raise TrustSurfaceError("certificate schema must be %s" % CERT_SCHEMA)
    cert_id = _nonempty_str(doc.get("certificate_id"), "certificate_id")
    issued = doc.get("issued_at")
    if issued is not None:
        _nonempty_str(issued, "issued_at")
    comps, weight_sum, claimed = validate_surface(doc.get("trust_surface"))
    min_gap = min(comps[name]["weight"] for name in COMPONENTS)
    overlap_report = None
    if doc.get("overlap_audit") is not None:
        kernels, epsilon = validate_overlap(doc["overlap_audit"])
        overlap_report = analyze_overlap(kernels, epsilon)
    return {
        "schema": REPORT_SCHEMA,
        "valid": True,
        "certificate_id": cert_id,
        "issued_at": issued,
        "surface": {
            "component_names": list(COMPONENTS),
            "component_count": len(COMPONENTS),
            "weight_sum": weight_sum,
            "claimed_weight": claimed,
            "claimed_weight_ok": True,
            "minimal_proper_subset_gap": min_gap,
        },
        "overlap": overlap_report,
    }


def _base_surface(weight=1.0):
    return {
        "schema": SURFACE_SCHEMA,
        "components": {
            "hash_function": {"pin": "SHA-256", "weight": weight},
            "verification_kernel": {"pin": "kernel-v1", "weight": weight},
            "firmware_toolchain_bootstrap": {"pin": "bootstrap-v1", "weight": weight},
            "statement_encoding": {"pin": "utf8-json-v1", "weight": weight},
            "axiom_set": {"pin": "axioms-v1", "weight": weight},
        },
        "claimed_weight": 5.0 * weight,
    }


def _base_cert():
    return {
        "schema": CERT_SCHEMA,
        "certificate_id": "TS-TEST-001",
        "issued_at": "2027-01-01",
        "trust_surface": _base_surface(),
    }


def run_selftest():
    cases = []

    def add(name, ok):
        cases.append((name, bool(ok)))

    rep = build_report(_base_cert())
    add("five-component surface passes", rep["surface"]["component_count"] == 5)
    add("weight sum is 5", abs(rep["surface"]["weight_sum"] - 5.0) < 1e-12)
    add("minimal proper subset gap is 1", abs(rep["surface"]["minimal_proper_subset_gap"] - 1.0) < 1e-12)

    # Exact overlap example from the paper: a=0.45, b=0.45, N=2.
    cert = _base_cert()
    cert["overlap_audit"] = {
        "kernels": [
            {"id": "k1", "p": 0.9, "rho": 0.5, "w": 1.2},
            {"id": "k2", "p": 0.9, "rho": 0.5, "w": 1.2},
        ]
    }
    rep = build_report(cert)
    ov = rep["overlap"]
    add("exact overlap is 9/11", abs(ov["exact_overlap"] - 9.0 / 11.0) < 1e-12)
    add("unconditional product is 0.6525", abs(ov["unconditional_product_value"] - 0.6525) < 1e-12)
    add("unconditional product is strictly below exact", ov["unconditional_product_strictly_below_exact"] is True)
    add("exact lies between product and minimum marginal", ov["bounds_ok"] is True)
    add("weights >= 1 make truncated value a valid upper bound",
        ov["valid_upper_bound"] is True and ov["truncated_exact_overlap"] >= ov["exact_overlap"] - TOL)
    add("saturating weights give truncated value 1", abs(ov["truncated_exact_overlap"] - 1.0) < 1e-12)

    # Weights below 1 can reverse the inequality: p=(1/2,1/2), rho=0, w=(1/2,1).
    cert_bad_w = _base_cert()
    cert_bad_w["overlap_audit"] = {
        "kernels": [
            {"id": "k1", "p": 0.5, "rho": 0.0, "w": 0.5},
            {"id": "k2", "p": 0.5, "rho": 0.0, "w": 1.0},
        ]
    }
    ovb = build_report(cert_bad_w)["overlap"]
    add("sub-unit weight is flagged as invalid upper bound", ovb["valid_upper_bound"] is False)
    add("sub-unit weight counterexample is detected",
        abs(ovb["exact_overlap"] - 0.25) < 1e-12
        and abs(ovb["truncated_exact_overlap"] - 0.125) < 1e-12
        and ovb["counterexample_observed"] is True)

    # Perturbation: w=1, w'=1.05/0.95 within epsilon=0.1; Lipschitz bound N*epsilon=0.2.
    cert_pert = _base_cert()
    cert_pert["overlap_audit"] = {
        "epsilon": 0.1,
        "kernels": [
            {"id": "k1", "p": 0.9, "rho": 0.5, "w": 1.0, "w_prime": 1.05},
            {"id": "k2", "p": 0.9, "rho": 0.5, "w": 1.0, "w_prime": 0.95},
        ],
    }
    ovp = build_report(cert_pert)["overlap"]
    add("lipschitz bound is N*epsilon = 0.2", abs(ovp["lipschitz_bound"] - 0.2) < 1e-12)
    add("perturbed change stays within lipschitz bound",
        ovp["lipschitz_holds"] is True and ovp["perturbed_actual_change"] <= 0.2 + 1e-8)

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("TRUST_SURFACE SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def _expect_error(fn, *args):
    try:
        fn(*args)
    except TrustSurfaceError:
        return True
    return False


def run_poison():
    cert = _base_cert()
    missing = json.loads(json.dumps(cert))
    del missing["trust_surface"]["components"]["axiom_set"]
    extra = json.loads(json.dumps(cert))
    extra["trust_surface"]["components"]["extra_component"] = {"pin": "x", "weight": 1.0}
    mismatch = json.loads(json.dumps(cert))
    mismatch["trust_surface"]["claimed_weight"] = 4.0
    zero_weight = json.loads(json.dumps(cert))
    zero_weight["trust_surface"]["components"]["hash_function"]["weight"] = 0.0
    bad_p = _base_cert()
    bad_p["overlap_audit"] = {"kernels": [
        {"id": "k1", "p": 1.2, "rho": 0.5},
        {"id": "k2", "p": 0.5, "rho": 0.5},
    ]}
    bad_rho = _base_cert()
    bad_rho["overlap_audit"] = {"kernels": [
        {"id": "k1", "p": 0.5, "rho": -0.1},
        {"id": "k2", "p": 0.5, "rho": 0.5},
    ]}
    bad_w = _base_cert()
    bad_w["overlap_audit"] = {"kernels": [
        {"id": "k1", "p": 0.5, "rho": 0.5, "w": 0.0},
        {"id": "k2", "p": 0.5, "rho": 0.5},
    ]}
    bad_eps = _base_cert()
    bad_eps["overlap_audit"] = {"epsilon": 1.0, "kernels": [
        {"id": "k1", "p": 0.5, "rho": 0.5},
        {"id": "k2", "p": 0.5, "rho": 0.5},
    ]}
    bad_prime = _base_cert()
    bad_prime["overlap_audit"] = {"epsilon": 0.1, "kernels": [
        {"id": "k1", "p": 0.5, "rho": 0.5, "w": 1.0, "w_prime": 1.5},
        {"id": "k2", "p": 0.5, "rho": 0.5, "w": 1.0, "w_prime": 1.0},
    ]}
    one_kernel = _base_cert()
    one_kernel["overlap_audit"] = {"kernels": [{"id": "k1", "p": 0.5, "rho": 0.5}]}
    cases = [
        ("missing component rejected", _expect_error(build_report, missing)),
        ("extra component rejected", _expect_error(build_report, extra)),
        ("claimed weight mismatch rejected", _expect_error(build_report, mismatch)),
        ("zero weight rejected", _expect_error(build_report, zero_weight)),
        ("bad certificate schema rejected", _expect_error(build_report, dict(cert, schema="x"))),
        ("p > 1 rejected", _expect_error(build_report, bad_p)),
        ("rho < 0 rejected", _expect_error(build_report, bad_rho)),
        ("non-positive truncation weight rejected", _expect_error(build_report, bad_w)),
        ("epsilon >= 1 rejected", _expect_error(build_report, bad_eps)),
        ("w_prime outside relative perturbation rejected", _expect_error(build_report, bad_prime)),
        ("fewer than two kernels rejected", _expect_error(build_report, one_kernel)),
    ]

    bad = []
    for name, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
        if not ok:
            bad.append(name)
    print("TRUST_SURFACE POISON %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check-cert", help="path to a certificate JSON")
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true", help="check default certificate under --root")
    ap.add_argument("--json", action="store_true", help="print report JSON")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    args = ap.parse_args(argv)
    rc = 0
    if args.selftest:
        rc = max(rc, run_selftest())
    if args.poison:
        rc = max(rc, run_poison())
    target = args.check_cert
    if args.check and not target:
        target = str(Path(args.root) / DEFAULT_CERT_REL)
    if target:
        try:
            doc = json.loads(Path(target).read_text(encoding="utf-8"))
            report = build_report(doc)
        except (OSError, ValueError) as exc:
            print("TRUST_SURFACE ERROR: %s" % exc, file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            ov = report["overlap"]
            extra = ""
            if ov is not None:
                extra = " overlap=%s truncated=%s valid_upper=%s" % (
                    ("%.9f" % ov["exact_overlap"]),
                    ("%.9f" % ov["truncated_exact_overlap"]),
                    ov["valid_upper_bound"],
                )
            print("TRUST_SURFACE PASS id=%s components=%d weight_sum=%s%s" % (
                report["certificate_id"],
                report["surface"]["component_count"],
                ("%.6g" % report["surface"]["weight_sum"]),
                extra,
            ))
        return 0 if rc == 0 else rc
    if not (args.selftest or args.poison):
        ap.error("provide --check-cert, --check, --selftest, or --poison")
    return rc


if __name__ == "__main__":
    sys.exit(main())
