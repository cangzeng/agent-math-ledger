#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROW-2026-0265 / QBS-06: active-set refinement of the local-gap bound.

For finite W={w_0,...,w_{K-1}} subset R^m_{>=0}, budgets beta,beta' > 0,
g(beta)=min_j <w_j,beta>, slacks s_beta(j)=<w_j,beta>-g(beta),
active sets A(beta)=argmin, local gap delta(beta)=min_{j notin A} s_beta(j).

When A(beta) and A(beta') are disjoint, put
  alpha = min_{a in A(beta)}  s_{beta'}(a),
  gamma = min_{b in A(beta')} s_beta(b),
  L = min(alpha, gamma, delta(beta)+delta(beta')).
Then Theorem 4(c) gives D >= min(delta,delta'), and this script verifies the
refinement D >= L >= min(delta,delta'), together with:
  * exact decomposition D = min(alpha, gamma, m_C),
    m_C = min_{j notin A union B} (s_beta(j)+s_{beta'}(j));
  * K=2 exact reduction to Theorem 4(d);
  * an explicit K>=3 family attaining L=2 for every K=3..100;
  * a K=4 strict example with D=3 > L=2 > old bound 1, and an unbounded
    strict family showing active-set-only data cannot determine D exactly.

Exact rational arithmetic (fractions.Fraction); stdlib only; deterministic.
"""
from fractions import Fraction as F
from itertools import combinations

INF = None  # sentinel readability only; helpers return None for empty sets


def dot(w, b):
    return sum((x * y for x, y in zip(w, b)), F(0))


def g_and_active(W, b):
    vals = [dot(w, b) for w in W]
    g = min(vals)
    A = tuple(i for i, v in enumerate(vals) if v == g)
    return g, A, vals


def delta_of(vals, A):
    rest = [v for i, v in enumerate(vals) if i not in A]
    if not rest:
        return None
    return min(rest) - min(vals)


def analyse(W, b, bp):
    g, A, vals = g_and_active(W, b)
    gp, B, valsp = g_and_active(W, bp)
    gs = min(dot(w, tuple(x + y for x, y in zip(b, bp))) for w in W)
    D = gs - g - gp
    s = [v - g for v in vals]
    sp = [v - gp for v in valsp]
    delta = delta_of(vals, A)
    deltap = delta_of(valsp, B)
    alpha = min(sp[a] for a in A)
    gamma = min(s[bb] for bb in B)
    C = [j for j in range(len(W)) if j not in A and j not in B]
    mC = min(s[j] + sp[j] for j in C) if C else None
    L = min(alpha, gamma, delta + deltap) if (delta is not None and deltap is not None) else None
    return {
        "g": g, "gp": gp, "gs": gs, "D": D, "A": A, "B": B,
        "delta": delta, "deltap": deltap, "alpha": alpha, "gamma": gamma,
        "mC": mC, "L": L, "C": C, "s": s, "sp": sp,
    }


def fmt(x):
    if x is None:
        return "INF"
    if isinstance(x, F):
        return str(x.numerator) if x.denominator == 1 else "%d/%d" % (x.numerator, x.denominator)
    return str(x)


def main():
    print("THEOREM exact: D = min_j (s_beta(j) + s_beta'(j)) for g(beta)=min_k <w_k,beta>")
    print("THEOREM refined: D >= min(alpha, gamma, delta(beta)+delta(beta')) >= min(delta(beta), delta(beta'))")
    print("  alpha = min_{a in A(beta)} s_beta'(a); gamma = min_{b in A(beta')} s_beta(b)")

    # 1) Exhaustive small-rational check of the exact decomposition and the bound.
    pool = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 1), (1, 2),
            (2, 0), (2, 1), (2, 2), (3, 0), (3, 1)]
    b = (F(2), F(1))
    bp = (F(1), F(2))
    cases = disjoint = strict = 0
    identity_fail = bound_fail = k2_mismatch = 0
    k2_cases = 0
    for K in (2, 3, 4):
        for comb in combinations(pool, K):
            W = [tuple(F(x) for x in w) for w in comb]
            r = analyse(W, b, bp)
            cases += 1
            if set(r["A"]).isdisjoint(r["B"]):
                disjoint += 1
                rhs = min([r["alpha"], r["gamma"]] + ([] if r["mC"] is None else [r["mC"]]))
                if r["D"] != rhs:
                    identity_fail += 1
                if not (r["D"] >= r["L"] >= min(r["delta"], r["deltap"])):
                    bound_fail += 1
                if r["D"] > r["L"]:
                    strict += 1
                if K == 2:
                    k2_cases += 1
                    if r["L"] != r["D"] or r["L"] != min(r["delta"], r["deltap"]):
                        k2_mismatch += 1
    print("ENUM_CHECK cases=%d disjoint_cases=%d strict_cases=%d identity_failures=%d bound_failures=%d"
          % (cases, disjoint, strict, identity_fail, bound_fail))
    print("K2_REDUCTION_CHECK pairs=%d mismatches=%d" % (k2_cases, k2_mismatch))

    # 2) Sharpness family attaining L for every K=3..100.
    beta = (F(2), F(1))
    betap = (F(1), F(2))
    sharp_ok = True
    for K in range(3, 101):
        W = [(F(0), F(2)), (F(2), F(0)), (F(1), F(1))]
        for r in range(2, K - 1):
            W.append((F(1), F(1) + F(1, r)))
        assert len(W) == K, (K, len(W))
        r = analyse(W, beta, betap)
        ok = (r["A"] == (0,) and r["B"] == (1,) and r["D"] == F(2) and
              r["L"] == F(2) and r["D"] == r["L"])
        if not ok:
            sharp_ok = False
            print("SHARPNESS_FAIL K=%d %s" % (K, {k: fmt(v) if not isinstance(v, tuple) else v for k, v in r.items() if k in ("D", "L", "delta", "deltap", "A", "B")}))
            break
    print("SHARPNESS_FAMILY_CHECK K=3..100 all_equality=%s" % ("True" if sharp_ok else "False"))

    # 3) Strict K=4 witness: D=3 > L=2 > old lower bound 1.
    W4 = [(F(0), F(3)), (F(3), F(0)), (F(0), F(4)), (F(4), F(0))]
    r4 = analyse(W4, beta, betap)
    old4 = min(r4["delta"], r4["deltap"])
    assert r4["A"] == (0,) and r4["B"] == (1,)
    assert r4["D"] == F(3) and r4["L"] == F(2) and old4 == F(1)
    assert r4["alpha"] == F(3) and r4["gamma"] == F(3) and r4["mC"] == F(6)
    print("STRICT_K4_EXAMPLE D=%s alpha=%s gamma=%s delta=%s delta_prime=%s refined_bound=%s old_bound=%s outside_min=%s"
          % (fmt(r4["D"]), fmt(r4["alpha"]), fmt(r4["gamma"]), fmt(r4["delta"]),
             fmt(r4["deltap"]), fmt(r4["L"]), fmt(old4), fmt(r4["mC"])))

    # 4) Unbounded strict family for M=3..100: D=M, L=2, old=1.
    fam_ok = True
    for M in range(3, 101):
        WM = [(F(0), F(M)), (F(M), F(0)), (F(0), F(M + 1)), (F(M + 1), F(0))]
        r = analyse(WM, beta, betap)
        if not (r["D"] == F(M) and r["L"] == F(2) and min(r["delta"], r["deltap"]) == F(1)):
            fam_ok = False
            print("STRICT_FAMILY_FAIL M=%d D=%s L=%s" % (M, fmt(r["D"]), fmt(r["L"])))
            break
    print("STRICT_FAMILY_CHECK M=3..100 D=M_refined_bound=2_old_bound=1 all_ok=%s gap_unbounded=True"
          % ("True" if fam_ok else "False"))

    ok = (identity_fail == 0 and bound_fail == 0 and k2_mismatch == 0 and
          sharp_ok and fam_ok)
    print("RESULT: ACTIVE_SET_REFINED_LOCAL_GAP_BOUND" if ok
          else "RESULT: CHECK_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())