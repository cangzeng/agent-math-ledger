#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROW-2026-0267 / QBS-08: one-sided Hausdorff-Lipschitz modulus for max F.

On a compact metric space (A,d), for nonempty compact C,D define the
one-sided Hausdorff excess e(C,D)=sup_{a in C} dist(a,D).  If F is
tau-Lipschitz and e(C(beta),C(beta0)) <= L|beta-beta0|, then
G(beta)=max_{a in C(beta)}F(a) satisfies
    G(beta) <= G(beta0) + tau*L*|beta-beta0|.
If also e(C(beta0),C(beta)) <= L|beta-beta0|, then
    |G(beta)-G(beta0)| <= tau*L*|beta-beta0|.
The script verifies these bounds exactly on finite point subsets of a
rational line, checks tightness, and checks two counterexamples showing
that one-sided Lipschitz data does not give the two-sided conclusion of
Theorem 7 when the other side or the reverse excess is not controlled.

Stdlib only, exact fractions, deterministic.
"""
from fractions import Fraction as F
from itertools import combinations


def dist_set(x, D):
    return min(abs(x - y) for y in D)


def excess(C, D):
    return max(dist_set(x, D) for x in C)


def G(C, Ffun):
    return max(Ffun(x) for x in C)


def subsets(points):
    out = []
    for r in range(1, len(points) + 1):
        for c in combinations(points, r):
            out.append(tuple(c))
    return out


def main():
    print("THEOREM upper modulus: e(C(beta),C(beta0))<=L|db| => G(beta)<=G(beta0)+tau*L|db| for tau-Lipschitz F")
    print("THEOREM full modulus: also e(C(beta0),C(beta))<=L|db| => |G(beta)-G(beta0)|<=tau*L|db|")

    points = [F(0), F(1, 2), F(1), F(3, 2), F(2)]
    subs = subsets(points)
    Ffun = lambda x: x  # 1-Lipschitz on R
    checked_upper = bad_upper = checked_full = bad_full = 0
    L = F(1)
    delta = F(1, 2)
    for C0 in subs:
        for C1 in subs:
            if excess(C1, C0) <= L * delta:
                checked_upper += 1
                if G(C1, Ffun) > G(C0, Ffun) + F(1) * L * delta:
                    bad_upper += 1
            if excess(C1, C0) <= L * delta and excess(C0, C1) <= L * delta:
                checked_full += 1
                if abs(G(C1, Ffun) - G(C0, Ffun)) > F(1) * L * delta:
                    bad_full += 1
    print("FINITE_SET_CHECK upper_cases=%d upper_failures=%d full_cases=%d full_failures=%d"
          % (checked_upper, bad_upper, checked_full, bad_full))

    # tau=2 check on scaled objective
    F2 = lambda x: 2 * x
    checked2 = bad2 = 0
    for C0 in subs:
        for C1 in subs:
            if excess(C1, C0) <= L * delta:
                checked2 += 1
                if G(C1, F2) > G(C0, F2) + F(2) * L * delta:
                    bad2 += 1
    print("LIPSCHITZ_TAU2_CHECK cases=%d failures=%d" % (checked2, bad2))

    # Tightness: C0={0}, C1={3/2}, gap delta=1/2, L=3 -> bound tau=1 gives 3/2.
    C0, C1 = (F(0),), (F(3, 2),)
    e = excess(C1, C0)
    Lb = e / F(1, 2)
    gap = G(C1, Ffun) - G(C0, Ffun)
    print("TIGHT_EXAMPLE e=%s delta=%s L=%s G_gap=%s bound=%s tight=%s"
          % (e, F(1, 2), Lb, gap, F(1) * Lb * F(1, 2), gap == F(1) * Lb * F(1, 2)))

    # Counterexample 1: right-side one-sided Lipschitz L=1; jump from left; C is
    # neither US nor LS at 0; G is not US at 0.
    # C(b)={1} for b<0, C(0)={0}, C(b)={b} for b>0 (A=[0,1], d absolute).
    eps = F(1, 4)
    C0 = (F(0),)
    C_right = (eps,)
    C_left = (F(1),)
    er = excess(C_right, C0)
    # right-hand ratio e(C(b),C(0))/b = 1 <= L=1
    right_ok = er <= F(1) * eps
    # left jump in G: G(0)=0, G(-eps)=1
    jump_left = G(C_left, Ffun) - G(C0, Ffun)
    print("COUNTEREXAMPLE_RIGHT_ONE_SIDED eps=%s e_right=%s right_ok=%s left_G_jump=%s C0=%s C_left=%s"
          % (eps, er, right_ok, jump_left, C0, C_left))
    # At 0: sequence beta_n -> 0^- gives points 1 not -> 0 (US fails);
    # a=0 in C(0) has no close point in C(beta_n) (LS fails).
    us_fail = excess(C_left, C0) == F(1)
    ls_fail = excess(C0, C_left) == F(1)
    print("COUNTEREXAMPLE_BOTH_SEMICONT_FAIL us_fail=%s ls_fail=%s right_upper_lipschitz=L1" % (us_fail, ls_fail))

    # Counterexample 2: upper excess 0 on BOTH sides (L=0), lower excess fails:
    # C(0)={0,1}, C(b)={0} for b!=0; G(0)=2, G(b)=0 downward jump; C is not LS.
    C0b = (F(0), F(1))
    Cb = (F(0),)
    e_upper = excess(Cb, C0b)
    e_lower = excess(C0b, Cb)
    print("COUNTEREXAMPLE_UPPER_ONLY e_upper=%s e_lower=%s G0=%s G_other=%s downward_jump=%s"
          % (e_upper, e_lower, G(C0b, Ffun), G(Cb, Ffun), G(C0b, Ffun) - G(Cb, Ffun)))

    ok = (bad_upper == 0 and bad_full == 0 and bad2 == 0 and
          right_ok and jump_left == F(1) and us_fail and ls_fail and
          e_upper == F(0) and e_lower == F(1))
    print("RESULT: ONE_SIDED_HAUSDORFF_LIPSCHITZ_MODULUS" if ok else "RESULT: CHECK_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())