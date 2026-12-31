#!/usr/bin/env python3
"""Bounded calibration for Ladder-U U-1 (equal-channel small coupling).

For the 4x4 two-channel block matrix L(eps) = [[mu I, eps I],[eps I, mu I]]
with mu = 1, computes det(L - lambda I) exactly as a bivariate polynomial in
x = mu - lambda and eps, and verifies the identity (x^2 - eps^2)^2.  At the
degenerate point lambda = mu (x = 0), the Schur denominator vanishes and the
leading determinant order is eps^4.  Exact algebra calibration; not the general
U-1 expansion for arbitrary blocks.
"""
from fractions import Fraction


# bivariate polynomial dict {(i,j): Fraction}, exponents of (x, e)
def padd(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, Fraction(0)) + v
        if out[k] == 0:
            del out[k]
    return out


def pmul(a, b):
    out = {}
    for (i, j), v in a.items():
        for (k, l), w in b.items():
            key = (i + k, j + l)
            out[key] = out.get(key, Fraction(0)) + v * w
            if out[key] == 0:
                del out[key]
    return out


def psub(a, b):
    return padd(a, {k: -v for k, v in b.items()})


def det4_bivariate(M):
    from itertools import permutations
    n = len(M)
    total = {}
    for perm in permutations(range(n)):
        # sign of permutation
        inv = sum(1 for i in range(n) for j in range(i + 1, n) if perm[i] > perm[j])
        term = {(0, 0): Fraction(1 if inv % 2 == 0 else -1)}
        for i in range(n):
            term = pmul(term, M[i][perm[i]])
        total = padd(total, term)
    return total


def main():
    x = {(1, 0): Fraction(1)}
    e = {(0, 1): Fraction(1)}
    zero = {}
    # blocks: x I_2 on diagonal, e I_2 off-diagonal
    M = [
        [x, zero, e, zero],
        [zero, x, zero, e],
        [e, zero, x, zero],
        [zero, e, zero, x],
    ]
    det = det4_bivariate(M)
    expected = pmul(psub(pmul(x, x), pmul(e, e)), psub(pmul(x, x), pmul(e, e)))
    assert det == expected, (det, expected)
    # at x=0, only the e^4 term survives with coefficient 1
    at_x0 = {k: v for k, v in det.items() if k[0] == 0}
    assert at_x0 == {(0, 4): Fraction(1)}, at_x0
    # verify by exact evaluation at a rational grid point
    for lv in (Fraction(0), Fraction(1, 2), Fraction(1)):
        for ev in (Fraction(0), Fraction(1, 3)):
            # x = 1 - lambda
            xv = Fraction(1) - lv
            val = sum(c * (xv ** i) * (ev ** j) for (i, j), c in det.items())
            assert val == (xv * xv - ev * ev) ** 2
    print('RESULT: LADDER_U_U1_DEGENERATE_BLOCK det_identity_terms=%d x0_leading_eps_order=4 x0_coefficient=1 evaluation_checks=6' % len(det))


if __name__ == '__main__':
    main()
