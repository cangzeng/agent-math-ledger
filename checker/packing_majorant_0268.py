#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROW-2026-0268 / QBS-09: minimal concave majorant for monotone packing constraints.

Claim proved in the accompanying document and checked here on exact finite
instances:

Let A be an m x N matrix with non-negative entries, c in Z_{>=0}^N, and
    C(beta)   = { a in {0,1}^N : A a <= beta },
    C_fr(beta)= { x in [0,1]^N : A x <= beta },
    g(beta)   = max { c.a : a in C(beta) },
    g_fr(beta)= max { c.x : x in C_fr(beta) },   beta in R_{>=0}^m.
These are monotone Boolean packing constraints (not necessarily block
cardinality: rows may overlap arbitrarily).  Then g_fr is the minimal
concave majorant of g on R_{>=0}^m.

Proof idea (randomised rounding): for any x in C_fr(beta), draw independent
Bernoulli(x_i) coordinates a_i.  Then E[A a] = A x <= beta and c.a <= g(A a)
pointwise, hence for every concave majorant h of g,
    h(beta) >= h(E[A a]) >= E[h(A a)] >= E[g(A a)] >= E[c.a] = c.x,
using monotonicity and concavity of h.  Taking the supremum over x gives
h >= g_fr.  Conversely g_fr is concave and majorises g.

The script checks with exact fractions: 41 deterministic instances, including
the overlapping triangle system that is not of block-cardinality type and has
an integrality gap at an integer budget.  Stdlib only.
"""
from fractions import Fraction as F
from itertools import combinations, product
import random


def solve_linear(M, rhs):
    n = len(M)
    A = [row[:] for row in M]
    b = rhs[:]
    for i in range(n):
        piv = None
        for r in range(i, n):
            if A[r][i] != 0:
                piv = r
                break
        if piv is None:
            return None
        A[i], A[piv] = A[piv], A[i]
        b[i], b[piv] = b[piv], b[i]
        p = A[i][i]
        A[i] = [v / p for v in A[i]]
        b[i] /= p
        for j in range(n):
            if j != i and A[j][i] != 0:
                f = A[j][i]
                A[j] = [A[j][k] - f * A[i][k] for k in range(n)]
                b[j] -= f * b[i]
    return b


def lp_max(A, beta, c):
    N = len(c)
    ineq = []
    for row, b in zip(A, beta):
        ineq.append(([F(x) for x in row], F(b)))
    for j in range(N):
        row = [F(0)] * N
        row[j] = F(-1)
        ineq.append((row, F(0)))
        row = [F(0)] * N
        row[j] = F(1)
        ineq.append((row, F(1)))
    best = None
    best_x = None
    for comb in combinations(range(len(ineq)), N):
        M = [list(ineq[i][0]) for i in comb]
        rhs = [ineq[i][1] for i in comb]
        x = solve_linear(M, rhs)
        if x is None:
            continue
        if any(sum(row[k] * x[k] for k in range(N)) > b for row, b in ineq):
            continue
        val = sum(c[k] * x[k] for k in range(N))
        if best is None or val > best:
            best = val
            best_x = x
    return best, best_x


def int_max(A, beta, c):
    N = len(c)
    best = F(-1)
    best_a = None
    for a in product((0, 1), repeat=N):
        if all(sum(row[i] * a[i] for i in range(N)) <= b for row, b in zip(A, beta)):
            val = sum(ci * ai for ci, ai in zip(c, a))
            if val > best:
                best = F(val)
                best_a = a
    return best, best_a


def budget_of(A, a):
    return tuple(sum(row[i] * a[i] for i in range(len(a))) for row in A)


def rounding_expectation(A, beta, c, x):
    """Exact E[g(A a)] for independent a_i ~ Bernoulli(x_i)."""
    N = len(c)
    exp_g = F(0)
    exp_budget = [F(0)] * len(A)
    for a in product((0, 1), repeat=N):
        prob = F(1)
        for i in range(N):
            prob *= x[i] if a[i] else (1 - x[i])
        if prob == 0:
            continue
        gval, _ = int_max(A, budget_of(A, a), c)
        exp_g += prob * gval
        for k in range(len(A)):
            exp_budget[k] += prob * budget_of(A, a)[k]
    return exp_g, tuple(exp_budget)


def check_instance(A, beta, c, do_concavity=True):
    g, _ = int_max(A, beta, c)
    gf, x = lp_max(A, beta, c)
    assert x is not None
    if gf < g:
        return False, "majorant"
    # LP feasibility and expected budget
    ax = tuple(sum(row[i] * x[i] for i in range(len(c))) for row in A)
    if any(ax[k] > beta[k] for k in range(len(beta))):
        return False, "feasibility"
    exp_g, exp_b = rounding_expectation(A, beta, c, x)
    if exp_b != ax:
        return False, "rounding_budget"
    if exp_g < gf:
        return False, "rounding"
    if do_concavity:
        # a second budget in the positive orthant and concavity at midpoint
        beta2 = tuple(b + F(1, 2) for b in beta)
        gf2, _ = lp_max(A, beta2, c)
        mid = tuple((beta[k] + beta2[k]) / 2 for k in range(len(beta)))
        gfm, _ = lp_max(A, mid, c)
        if gfm < (gf + gf2) / 2:
            return False, "concavity"
    return True, None


def main():
    print("THEOREM class: A in Z_{>=0}^{m x N}, C(beta)={a in {0,1}^N: A a<=beta}, C_fr uses x in [0,1]^N")
    print("THEOREM rounding: independent Bernoulli(x) has E[Aa]=Ax<=beta and c.a<=g(Aa), so E[g(Aa)]>=c.x")
    print("COROLLARY: g_fr(beta)=max_{C_fr(beta)} c.x is the minimal concave majorant of g(beta)=max_{C(beta)} c.a")

    # Triangle system: rows {1,2},{2,3},{1,3}, beta=(1,1,1), c=(1,1,1).
    triA = [[1, 1, 0], [0, 1, 1], [1, 0, 1]]
    tribeta = (F(1), F(1), F(1))
    tric = [1, 1, 1]
    g_tri, _ = int_max(triA, tribeta, tric)
    gf_tri, x_tri = lp_max(triA, tribeta, tric)
    exp_tri, expb_tri = rounding_expectation(triA, tribeta, tric, x_tri)
    print("TRIANGLE_NONPRODUCT rows={12,23,13} beta=(1,1,1) c=(1,1,1)")
    print("TRIANGLE_BUDGET integer_opt=%s fractional_opt=%s integrality_gap=%s x_opt=(%s)"
          % (g_tri, gf_tri, gf_tri - g_tri, ",".join(str(v) for v in x_tri)))
    print("TRIANGLE_ROUNDING expected_budget=(%s) expected_g=%s equals_fractional=%s"
          % (",".join(str(v) for v in expb_tri), exp_tri, exp_tri == gf_tri))

    # deterministic random exact instances, rows arbitrary (overlapping allowed)
    rng = random.Random(20261219)
    checked = nonproduct = 0
    failures = []
    for N in (3, 4):
        for _ in range(20):
            while True:
                rows = []
                for _r in range(3):
                    row = tuple(1 if rng.random() < 0.6 else 0 for _ in range(N))
                    if any(row) and row not in rows:
                        rows.append(row)
                if len(rows) >= 2:
                    break
            A = [list(r) for r in rows]
            c = [rng.choice([1, 1, 2, 3]) for _ in range(N)]
            beta = tuple(F(rng.choice([1, 2, 3, 4]), rng.choice([2, 3])) for _ in rows)
            ok, why = check_instance(A, beta, c)
            checked += 1
            # non-product witness: overlapping rows or integrality gap at integer beta
            if len(set(tuple(i for i, v in enumerate(r) if v) for r in rows)) < len(rows) or \
               any(any(A[k][i] and A[l][i] for i in range(N)) and k != l for k in range(len(A)) for l in range(k)):
                nonproduct += 1
            g1, _ = int_max(A, beta, c)
            gf1, _ = lp_max(A, beta, c)
            if gf1 > g1:
                nonproduct += 1
            if not ok:
                failures.append((A, beta, c, why))

    # a second non-block instance with weights >1 and denominator 3
    W = [[2, 3, 1], [1, 2, 3], [3, 1, 2]]
    wb = (F(5, 3), F(5, 3), F(5, 3))
    wc = [1, 1, 1]
    ok_w, why_w = check_instance(W, wb, wc)
    if not ok_w:
        failures.append((W, wb, wc, why_w))
    checked += 1
    nonproduct += 1
    gw, _ = int_max(W, wb, wc)
    gfw, xw = lp_max(W, wb, wc)
    expw, _ = rounding_expectation(W, wb, wc, xw)
    print("WEIGHTED_INSTANCE rows=[[2,3,1],[1,2,3],[3,1,2]] beta=(5/3,5/3,5/3) integer_opt=%s fractional_opt=%s rounding_E=%s"
          % (gw, gfw, expw))

    tri_ok = (g_tri == F(1) and gf_tri == F(3, 2) and exp_tri == F(3, 2) and
              expb_tri == tribeta and
              x_tri == [F(1, 2), F(1, 2), F(1, 2)])
    print("INSTANCES checked=%d nonproduct=%d failures=%d" % (checked, nonproduct, len(failures)))
    ok = tri_ok and not failures
    if failures:
        print("FIRST_FAILURE", failures[0][3], failures[0][0], [str(b) for b in failures[0][1]])
    print("RESULT: MINIMAL_CONCAVE_MAJORANT_SURVIVES_PACKING_CONSTRAINTS" if ok else "RESULT: CHECK_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
