#!/usr/bin/env python3
"""Bounded calibration for Ladder-X X-5 (non-regular hypergraph tight value).

Enumerates all non-regular 3-uniform hypergraphs on n=5 vertices with m=3 and
m=4 edges, solves the fractional vertex-cover LP exactly over Q by enumerating
all basic feasible solutions, and checks the paper's exact sandwich
n/3 <= tau* <= m/d_min.  Records the strict-gap census.  Finite exact LP check;
X-5's general closed form / tight subclass remains open.
"""
from fractions import Fraction
from itertools import combinations
import hashlib


def solve_linear(A, b):
    """Exact Gaussian elimination; returns solution or None if singular."""
    n = len(A)
    M = [[Fraction(A[i][j]) for j in range(n)] + [Fraction(b[i])] for i in range(n)]
    for c in range(n):
        piv = None
        for r in range(c, n):
            if M[r][c] != 0:
                piv = r
                break
        if piv is None:
            return None
        M[c], M[piv] = M[piv], M[c]
        pv = M[c][c]
        for j in range(c, n + 1):
            M[c][j] /= pv
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]
                for j in range(c, n + 1):
                    M[r][j] -= f * M[c][j]
    return [M[i][n] for i in range(n)]


def lp_opt(n, edges):
    m = len(edges)
    inc = [[1 if v in e else 0 for e in edges] for v in range(n)]
    best = None
    for k in range(1, m + 1):
        for P in combinations(range(m), k):
            for T in combinations(range(n), k):
                A = [[inc[v][j] for j in P] for v in T]
                sol = solve_linear(A, [1] * k)
                if sol is None:
                    continue
                if any(x < 0 for x in sol):
                    continue
                y = [Fraction(0)] * m
                for j, x in zip(P, sol):
                    y[j] = x
                ok = all(sum(inc[v][j] * y[j] for j in range(m)) >= 1 for v in range(n))
                if not ok:
                    continue
                val = sum(y)
                if best is None or val < best:
                    best = val
    return best


def main():
    n = 5
    universe = list(combinations(range(n), 3))  # 10 triples
    h = hashlib.sha256()
    total = 0
    strict = 0
    lower_hit = 0
    upper_hit = 0
    by_m = {}
    first = None
    for m in (3, 4):
        gm_total = gm_strict = 0
        for edges in combinations(universe, m):
            deg = [0] * n
            for e in edges:
                for v in e:
                    deg[v] += 1
            dmin = min(deg)
            dmax = max(deg)
            if dmin == 0 or dmin == dmax:
                continue
            total += 1
            gm_total += 1
            opt = lp_opt(n, edges)
            assert opt is not None
            low = Fraction(n, 3)
            up = Fraction(m, dmin)
            assert low <= opt <= up, (edges, opt, low, up)
            if opt < up:
                strict += 1
                gm_strict += 1
            if opt == low:
                lower_hit += 1
            if opt == up:
                upper_hit += 1
            if first is None:
                first = (edges, opt, low, up)
            h.update(('%d|%s|%s;' % (m, edges, opt)).encode())
        by_m[m] = (gm_total, gm_strict)
    print('RESULT: LADDER_X_X5_NONREGULAR_LP n=5 r=3 hypergraphs=%d strict_inside_sandwich=%d lower_hit=%d upper_hit=%d m3_nonregular=%d m4_nonregular=%d first_opt=%s digest=%s' % (
        total, strict, lower_hit, upper_hit, by_m[3][0], by_m[4][0], first[1], h.hexdigest()))


if __name__ == '__main__':
    main()
