#!/usr/bin/env python3
"""Bounded calibration for QDF-K O-5 (exact rank census of (T, Omega) pairs).

Enumerates every nonempty sample subset T and nonempty character subset Omega on
G = Z2 x Z2 and G = Z2 x Z4, and computes the exact rank over Q(i) of the
exponential-evaluation matrix [chi(T, Omega)].  This is a finite boundary census,
not a proof of the general rank classification stated as O-5.

stdout is deterministic (stdlib only, no RNG, no clock, no network).
"""
from fractions import Fraction
from itertools import combinations
import hashlib
import sys


def gmul(a, b):
    return (a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0])


def gpow(a, e):
    r = (1, 0)
    for _ in range(e):
        r = gmul(r, a)
    return r


def ginv(a):
    den = a[0] * a[0] + a[1] * a[1]
    if den == 0:
        raise ZeroDivisionError
    return (Fraction(a[0], den), Fraction(-a[1], den))


def rank_gauss(M):
    """Exact rank of a matrix whose entries are Gaussian rationals."""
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
                factor = A[r][c]
                A[r] = [
                    (A[r][j][0] - gmul(factor, A[rank][j])[0],
                     A[r][j][1] - gmul(factor, A[rank][j])[1])
                    for j in range(cols)
                ]
        rank += 1
        if rank == rows:
            break
    return rank


def characters(G, kind):
    # G elements represented as (a,b). Values are Gaussian integers.
    out = []
    if kind == 'Z2xZ2':
        for (u, v) in G:
            out.append({(a, b): (-1 if ((u * a + v * b) % 2) else 1, 0) for (a, b) in G})
    elif kind == 'Z2xZ4':
        imag = (0, 1)
        for (u, v) in G:
            row = {}
            for (a, b) in G:
                sign = -1 if ((u * a) % 2) else 1
                val = gpow(imag, (v * b) % 4)
                row[(a, b)] = (sign * val[0], sign * val[1])
            out.append(row)
    return out


def census(kind, G):
    chars = characters(G, kind)
    n = len(G)
    subsets = []
    for r in range(1, n + 1):
        for S in combinations(range(n), r):
            subsets.append(S)
    total = 0
    singular = 0
    full = 0
    by_rank = {}
    digest = hashlib.sha256()
    for T in subsets:
        for Om in subsets:
            M = [[chars[c][G[t]] for c in Om] for t in T]
            rk = rank_gauss(M)
            total += 1
            by_rank[rk] = by_rank.get(rk, 0) + 1
            if rk < min(len(T), len(Om)):
                singular += 1
            if rk == min(len(T), len(Om)):
                full += 1
            digest.update(('%s|%s|%d;' % (T, Om, rk)).encode())
    return total, singular, full, by_rank, digest.hexdigest()


def main():
    # G = Z2 x Z2 and Z2 x Z4
    G4 = [(a, b) for a in range(2) for b in range(2)]
    G8 = [(a, b) for a in range(2) for b in range(4)]
    t4, s4, f4, r4, d4 = census('Z2xZ2', G4)
    t8, s8, f8, r8, d8 = census('Z2xZ4', G8)
    # sanity: subgroup theorem check on a concrete non-subgroup pair
    # T={00,10,01} is not a subgroup; Omega=full gives rank 3.
    chars4 = characters(G4, 'Z2xZ2')
    T = [(0, 0), (1, 0), (0, 1)]
    M = [[chars4[c][G4[t]] for c in range(4)] for t in range(3)]
    assert rank_gauss(M) == 3
    # known diagonal pair T=Omega={(0,0),(1,0)} has rank 2
    T2 = G4[:2]
    M2 = [[chars4[c][G4[t]] for c in [0, 1]] for t in [0, 1]]
    assert rank_gauss(M2) == 2
    assert t4 == 225 and t8 == 65025
    assert s4 > 0 and s8 > 0 and s8 > s4
    print('RESULT: QDF_K_O5_RANK_CENSUS G4_pairs=%d G4_singular=%d G4_full=%d G4_maxrank=%d G8_pairs=%d G8_singular=%d G8_full=%d G8_maxrank=%d G4_digest=%s G8_digest=%s' % (
        t4, s4, f4, max(r4), t8, s8, f8, max(r8), d4, d8))


if __name__ == '__main__':
    main()
