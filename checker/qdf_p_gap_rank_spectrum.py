#!/usr/bin/env python3
"""Bounded calibration for QDF-P O-3 (rank spectrum as gap positions vary).

For n=4, k=1, m=4 and D in {2,3}, enumerates every D-subset G of gaps in
{0,...,m+D-1}, forms the 4-by-4 sparse root-of-unity evaluation matrix on the
remaining exponents, and computes its exact rank over Q(i).  Reproduces the
paper's worked readings G={0,1,2}, {1,2,3}, {4,5,6} and prints the rank
spectrum counts.  Finite census only; not the general O-3 classification.
"""
from fractions import Fraction
from itertools import combinations
import hashlib


def gmul(a, b):
    return (a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0])


def gpow(a, e):
    r = (1, 0)
    for _ in range(e):
        r = gmul(r, a)
    return r


def ginv(a):
    den = a[0] * a[0] + a[1] * a[1]
    return (Fraction(a[0], den), Fraction(-a[1], den))


def rank_gauss(M):
    A = [[(Fraction(re), Fraction(im)) for re, im in row] for row in M]
    rows, cols = len(A), len(A[0]) if A else 0
    rank = 0
    for c in range(cols):
        piv = None
        for r in range(rank, rows):
            if A[r][c] != (0, 0):
                piv = r
                break
        if piv is None:
            continue
        A[rank], A[piv] = A[piv], A[rank]
        inv = ginv(A[rank][c])
        A[rank] = [gmul(x, inv) for x in A[rank]]
        for r in range(rows):
            if r != rank and A[r][c] != (0, 0):
                fac = A[r][c]
                A[r] = [
                    (A[r][j][0] - gmul(fac, A[rank][j])[0],
                     A[r][j][1] - gmul(fac, A[rank][j])[1])
                    for j in range(cols)
                ]
        rank += 1
        if rank == rows:
            break
    return rank


def rank_for(n, omega):
    roots = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    M = [[gpow(roots[j], k) for k in omega] for j in range(n)]
    return rank_gauss(M)


def main():
    h = hashlib.sha256()
    summary = []
    for D in (2, 3):
        m = 4
        Mmax = m + D - 1
        spectrum = {}
        total = 0
        for G in combinations(range(Mmax + 1), D):
            omega = [k for k in range(Mmax + 1) if k not in G]
            rk = rank_for(4, omega)
            total += 1
            spectrum[rk] = spectrum.get(rk, 0) + 1
            h.update(('D=%d|%s|%d;' % (D, G, rk)).encode())
        summary.append((D, total, spectrum))
    # worked examples from P Section 4.5
    assert rank_for(4, [k for k in range(7) if k not in (0, 1, 2)]) == 4
    assert rank_for(4, [k for k in range(7) if k not in (1, 2, 3)]) == 3
    assert rank_for(4, [k for k in range(7) if k not in (4, 5, 6)]) == 4
    parts = ' '.join('D%d_total=%d_D%d_spectrum=%s' % (
        D, total, D, ','.join('%d:%d' % (k, sp[k]) for k in sorted(sp))) for D, total, sp in summary)
    print('RESULT: QDF_P_O3_GAP_RANK_SPECTRUM n=4 m=4 %s examples_verified=3 digest=%s' % (parts, h.hexdigest()))


if __name__ == '__main__':
    main()
