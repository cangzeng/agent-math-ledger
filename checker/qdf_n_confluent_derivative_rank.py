#!/usr/bin/env python3
"""Bounded calibration for QDF-N O-3 (confluent nodes and derivative evaluation).

Nodes x = (0, 1, 3) with multiplicities (2, 1, 1): four Hermite rows
(value at 0, derivative at 0, value at 1, value at 3).  Enumerates every
4-element frequency subset Omega of {0,...,7} and computes the exact rational
rank of the confluent evaluation matrix, comparing it with the rank of the
distinct-node 3x4 evaluation matrix.  Bounded finite calibration, not the
general confluent gap-Toeplitz formula of O-3.
"""
from fractions import Fraction
from itertools import combinations
import hashlib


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


def confluent_rows(omega):
    rows = []
    # node 0 multiplicity 2: value x^k and derivative k*x^(k-1) at x=0
    rows.append([1 if k == 0 else 0 for k in omega])
    rows.append([1 if k == 1 else 0 for k in omega])
    # node 1 multiplicity 1
    rows.append([1 for k in omega])
    # node 3 multiplicity 1
    rows.append([3 ** k for k in omega])
    return rows


def distinct_rows(omega):
    return [[1 for k in omega], [1 for k in omega], [3 ** k for k in omega]]


def main():
    total = 0
    full_confluent = 0
    confluent_rank_dist = {}
    distinct_rank_dist = {}
    splitting = 0
    h = hashlib.sha256()
    for omega in combinations(range(8), 4):
        rk_c = rank_exact(confluent_rows(omega))
        rk_d = rank_exact(distinct_rows(omega))
        total += 1
        confluent_rank_dist[rk_c] = confluent_rank_dist.get(rk_c, 0) + 1
        distinct_rank_dist[rk_d] = distinct_rank_dist.get(rk_d, 0) + 1
        if rk_c == 4:
            full_confluent += 1
        if rk_c > rk_d:
            splitting += 1
        h.update(('%s|%d|%d;' % (omega, rk_c, rk_d)).encode())
    assert total == 70
    assert full_confluent > 0 and splitting > 0
    print('RESULT: QDF_N_O3_CONFLUENT_DERIVATIVE omega_pairs=%d full_confluent=%d confluent_beats_distinct=%d confluent_ranks=%s distinct_ranks=%s digest=%s' % (
        total, full_confluent, splitting,
        ','.join('%d:%d' % (k, confluent_rank_dist[k]) for k in sorted(confluent_rank_dist)),
        ','.join('%d:%d' % (k, distinct_rank_dist[k]) for k in sorted(distinct_rank_dist)),
        h.hexdigest()))


if __name__ == '__main__':
    main()
