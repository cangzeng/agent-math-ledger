#!/usr/bin/env python3
"""Bounded calibration for Ladder-T T-1 (non-orthogonal merge).

Enumerates small symmetric 3x3 integer numerators H and positive-definite Gram
matrices G.  For each pencil compares the naive diagonal quotient min_i H_ii/G_ii
with exact generalized Rayleigh quotients v^T H v / v^T G v on small integer
witness vectors v.  Positive instances show that principal diagonal readings do
not determine the least generalized eigenvalue when G != I.  Finite Q-arithmetic
calibration only; it does not claim a generalized Schur reduction theorem.
"""
from fractions import Fraction
import hashlib

# SPD Gram matrices (verified by exact leading principal minors)
GRAM = [
    [[2, 1, 0], [1, 2, 1], [0, 1, 2]],
    [[3, 1, 0], [1, 2, 0], [0, 0, 1]],
    [[2, -1, 0], [-1, 2, 0], [0, 0, 1]],
]


def det3(M):
    return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1])
            - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
            + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))


def is_spd(G):
    return (G[0][0] > 0
            and G[0][0] * G[1][1] - G[0][1] * G[1][0] > 0
            and det3(G) > 0)


def quad(M, v):
    s = 0
    for i in range(3):
        for j in range(3):
            s += v[i] * M[i][j] * v[j]
    return s


def main():
    assert all(is_spd(G) for G in GRAM)
    h = hashlib.sha256()
    pencils = 0
    separated = 0
    witness_example = None
    # enumerate upper-triangular entries of H in {-1,0,1}
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                for d in (-1, 0, 1):
                    for e in (-1, 0, 1):
                        for f in (-1, 0, 1):
                            H = [[a, b, c], [b, d, e], [c, e, f]]
                            for gi, G in enumerate(GRAM):
                                pencils += 1
                                naive = min(Fraction(H[i][i], G[i][i]) for i in range(3))
                                best = naive
                                bv = None
                                for x in (-1, 0, 1):
                                    for y in (-1, 0, 1):
                                        for z in (-1, 0, 1):
                                            if x == y == z == 0:
                                                continue
                                            v = [x, y, z]
                                            q = Fraction(quad(H, v), quad(G, v))
                                            if q < best:
                                                best = q
                                                bv = v
                                if bv is not None:
                                    separated += 1
                                    if witness_example is None:
                                        witness_example = (H, gi, bv, naive, best)
                                    h.update(('%s|%d|%s|%s;' % (H, gi, bv, best)).encode())
    assert pencils == 729 * len(GRAM) and separated > 0
    H, gi, bv, naive, best = witness_example
    print('RESULT: LADDER_T_T1_GENERALIZED_PENCIL pencils=%d naive_diagonal_fails=%d example_gram=%d example_v=%s example_naive=%s example_rayleigh=%s digest=%s' % (
        pencils, separated, gi, ','.join(map(str, bv)), naive, best, h.hexdigest()))


if __name__ == '__main__':
    main()
