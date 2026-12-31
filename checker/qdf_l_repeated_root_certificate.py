#!/usr/bin/env python3
"""Bounded calibration for QDF-L O-2 (repeated-node confluent exponential sums).

Example 6.2 uses mu_k = k * 1^k.  Its 2x2 Hankel determinant is -1 and Prony's
first step returns Q(z) = (z-1)^2, a repeated root.  For every larger s, the
s-by-s Hankel matrix of mu_k = k has rank exactly 2 (determinant zero), showing
that the ordinary invertible-Hankel certificate fails before the second step.
This is a finite calibration of the failure certificate; not a solution of O-2.
"""
from fractions import Fraction
import hashlib
from math import comb


def det_and_solve(matrix, rhs):
    n = len(matrix)
    A = [[Fraction(x) for x in row] + [Fraction(rhs[i])] for i, row in enumerate(matrix)]
    det = Fraction(1)
    sign = 1
    for c in range(n):
        piv = None
        for r in range(c, n):
            if A[r][c] != 0:
                piv = r
                break
        if piv is None:
            return Fraction(0), None
        if piv != c:
            A[c], A[piv] = A[piv], A[c]
            sign = -sign
        pv = A[c][c]
        det *= pv
        for r in range(c + 1, n):
            if A[r][c] != 0:
                f = A[r][c] / pv
                for k in range(c, n + 1):
                    A[r][k] -= f * A[c][k]
    sol = [Fraction(0)] * n
    for i in range(n - 1, -1, -1):
        s = A[i][n] - sum(A[i][j] * sol[j] for j in range(i + 1, n))
        sol[i] = s / A[i][i]
    return sign * det, sol


def rank_exact(M):
    A = [[Fraction(x) for x in row] for row in M]
    rows, cols = len(A), len(A[0]) if A else 0
    rank = 0
    for c in range(cols):
        piv = None
        for r in range(rank, rows):
            if A[r][c] != 0:
                piv = r
                break
        if piv is None:
            continue
        A[rank], A[piv] = A[piv], A[rank]
        pv = A[rank][c]
        for r in range(rows):
            if r != rank and A[r][c] != 0:
                f = A[r][c] / pv
                for j in range(c, cols):
                    A[r][j] -= f * A[rank][j]
        rank += 1
    return rank


def main():
    h = hashlib.sha256()
    # s = 2: Example 6.2 exact certificate
    mu2 = [Fraction(0), Fraction(1), Fraction(2), Fraction(3)]
    H2 = [[mu2[i + j] for j in range(2)] for i in range(2)]
    det2, q2 = det_and_solve(H2, [-mu2[2], -mu2[3]])
    assert det2 == -1 and q2 == [Fraction(1), Fraction(-2)]
    coeff2 = [q2[0], q2[1], Fraction(1)]
    assert coeff2 == [Fraction(comb(2, j) * (-1) ** (2 - j)) for j in range(3)]
    assert sum(coeff2) == 0 and sum(j * coeff2[j] for j in range(1, 3)) == 0

    # s = 3..8: Hankel rank collapses to 2, determinant zero
    ranks = {}
    for s in range(3, 9):
        mu = [Fraction(k) for k in range(2 * s)]
        H = [[mu[i + j] for j in range(s)] for i in range(s)]
        det, _ = det_and_solve(H, [-mu[s + i] for i in range(s)])
        rk = rank_exact(H)
        assert det == 0 and rk == 2, (s, det, rk)
        ranks[s] = rk
    h.update(('s2_det=%s;q=%s;ranks=%s;' % (det2, ','.join(str(x) for x in q2), ranks)).encode())
    print('RESULT: QDF_L_O2_REPEATED_ROOT example_s2_det=-1 example_s2_q=1,-2 example_root=(z-1)^2 s3_to_s8_hankel_rank=2 s3_to_s8_det=0 checks=6 digest=%s' % h.hexdigest())


if __name__ == '__main__':
    main()
