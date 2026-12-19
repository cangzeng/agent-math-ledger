#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROW-2026-0266 / QBS-07: unbounded negative defect in coupled logical families.

For m block-cardinality classes of sizes n_j with budgets beta_j >= 0 and a
coupling budget beta_0 >= 0 (constraint |S| <= beta_0), the extremal value is

    f(beta_0, beta_1, ..., beta_m)
      = min(floor(beta_0), sum_j min(floor(beta_j), n_j)).

We verify by exact enumeration of all subsets for small m,n that this formula
equals max |S|, then verify:
  * the general monotonicity bounds D(b,b') >= -min(f(b),f(b')) and, for b=b',
    D(b,b) >= -f(b), so D/f(b) >= -1 and D/(f(b)+f(b')) >= -1/2;
  * for every N=1..200, the two-class family n=(N,1), b=b'=(N,N,1/3) has
    f(b)=N, f(2b)=N, D=-N, D/f(b)=-1 exactly, while the fractional-part sum is
    constantly 1/3 and |D|=N is unbounded;
  * the same family has total class size N+1 and D/(n_1+n_2)=-N/(N+1) -> -1.

Stdlib only, exact fractions, deterministic.
"""
from fractions import Fraction as F
from itertools import product

FLOOR = lambda x: x.numerator // x.denominator


def f_formula(n, b):
    # b = (beta_0, beta_1, ..., beta_m)
    cap = sum(min(FLOOR(b[j + 1]), n[j]) for j in range(len(n)))
    return min(FLOOR(b[0]), cap)


def f_bruteforce(n, b):
    total = sum(n)
    best = 0
    for mask in range(1 << total):
        sel = [(mask >> i) & 1 for i in range(total)]
        idx = 0
        cnt = 0
        ok = True
        for j, nj in enumerate(n):
            cj = sum(sel[idx:idx + nj])
            idx += nj
            cnt += cj
            if F(cj) > b[j + 1]:
                ok = False
                break
        if ok and F(cnt) <= b[0]:
            best = max(best, cnt)
    return best


def defect(n, b, bp):
    return f_formula(n, tuple(x + y for x, y in zip(b, bp))) - f_formula(n, b) - f_formula(n, bp)


def main():
    print("THEOREM f(beta_0,beta_1,...,beta_m)=min(floor(beta_0), sum_j min(floor(beta_j),n_j))")

    # 1) brute-force subset enumeration vs closed form
    grid = [F(0), F(1, 3), F(2, 3), F(1), F(4, 3), F(3, 2), F(2)]
    cases = mismatches = 0
    for n in [(1, 1), (1, 2), (2, 1), (2, 2), (1, 1, 1), (2, 1, 1)]:
        m = len(n)
        for vals in product(grid, repeat=m + 1):
            cases += 1
            if f_formula(n, vals) != f_bruteforce(n, vals):
                mismatches += 1
    print("SUBSET_ENUM_CHECK cases=%d mismatches=%d" % (cases, mismatches))

    # 2) general monotonicity bounds over a small budget grid (two classes size 3,2)
    n = (3, 2)
    bgrid = [F(0), F(1, 3), F(1), F(5, 3), F(2), F(7, 3), F(3)]
    pairs = bad_neg_min = bad_sum = 0
    for b1 in product(bgrid, repeat=3):
        for b2 in product(bgrid, repeat=3):
            pairs += 1
            f1, f2 = f_formula(n, b1), f_formula(n, b2)
            D = defect(n, b1, b2)
            if D < -min(f1, f2):
                bad_neg_min += 1
            if f1 + f2 > 0 and F(D, 1) < -F(f1 + f2) / 2:
                bad_sum += 1
    print("MONOTONICITY_BOUND_CHECK pairs=%d failures_D_ge_neg_min=%d failures_D_over_sum_ge_neg_half=%d"
          % (pairs, bad_neg_min, bad_sum))

    # 3) unbounded negative defect family n=(N,1), beta=(N,N,1/3)
    family_ok = True
    Ns = [1, 2, 5, 10, 50, 100, 200]
    for N in range(1, 201):
        n = (N, 1)
        b = (F(N), F(N), F(1, 3))
        f1 = f_formula(n, b)
        f2 = f_formula(n, tuple(2 * x for x in b))
        D = f2 - 2 * f1
        frac_sum = sum(x - FLOOR(x) for x in b)
        if not (f1 == N and f2 == N and D == -N and F(D, N) == F(-1) and frac_sum == F(1, 3)):
            family_ok = False
            print("FAMILY_FAIL N=%d f1=%s f2=%s D=%s frac=%s" % (N, f1, f2, D, frac_sum))
            break
    print("UNBOUNDED_NEGATIVE_DEFECT_FAMILY N=1..200 all_ok=%s frac_part_sum_constant=1/3 |D|=N_unbounded=True"
          % ("True" if family_ok else "False"))
    for N in Ns:
        n = (N, 1)
        b = (F(N), F(N), F(1, 3))
        D = defect(n, b, b)
        print("  N=%d f=%d D=%s D_over_f=%s total_class_size=%d D_over_total_size=%s"
              % (N, f_formula(n, b), D, F(D, f_formula(n, b)), N + 1, F(D, N + 1)))

    # 4) exact equality D=-f(b) characterization witness requires f(2b)=f(b)
    n = (8, 1)
    b = (F(8), F(8), F(1, 3))
    D = defect(n, b, b)
    print("EXACT_RATIO_MINUS_ONE N=8 f=%d f(2b)=%d D=%d D_over_f=%s"
          % (f_formula(n, b), f_formula(n, tuple(2 * x for x in b)), D, F(D, f_formula(n, b))))

    ok = (mismatches == 0 and bad_neg_min == 0 and bad_sum == 0 and family_ok)
    print("RESULT: COUPLED_LOGICAL_DEFECT_RATIO_MINUS_ONE_UNBOUNDED" if ok
          else "RESULT: CHECK_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())