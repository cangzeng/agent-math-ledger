#!/usr/bin/env python3
"""Bounded calibration for QDF-R R-1 (non-equal-weight multiplicity families).

For n=4 with multiplicities k_j in {1,2}, computes Q(t)=prod(t-zeta_j)^{k_j}
over Q(i) and records the first coefficient outside the equal-multiplicity
binomial support together with the number of nonzero terms.  Every unequal
family is non-binomial (more than two nonzero coefficients); this supplies the
forcing coefficient q_u asked for by R-1 on a finite family.  It is a bounded
calibration, not a generalized Schur-function classification.
"""
from fractions import Fraction
from itertools import product
import hashlib


def gadd(a, b):
    return (a[0] + b[0], a[1] + b[1])


def gsub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def gmul(a, b):
    return (a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0])


def pmul(a, b):
    out = [(Fraction(0), Fraction(0))] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] = gadd(out[i + j], gmul(x, y))
    return out


def Q_poly(roots, ks):
    Q = [(Fraction(1), Fraction(0))]
    for root, k in zip(roots, ks):
        for _ in range(k):
            Q = pmul(Q, [gsub((Fraction(0), Fraction(0)), root), (Fraction(1), Fraction(0))])
    return Q


def main():
    roots = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    h = hashlib.sha256()
    count = 0
    non_binomial = 0
    first_forcing = None
    min_terms = 99
    for ks in product((1, 2), repeat=4):
        if all(k == ks[0] for k in ks):
            continue
        Q = Q_poly(roots, ks)
        nz = [(i, c) for i, c in enumerate(Q) if c != (0, 0)]
        count += 1
        min_terms = min(min_terms, len(nz))
        if len(nz) > 2:
            non_binomial += 1
        outside = [(i, c) for i, c in nz if i % 4 != 0]
        assert outside, (ks, nz)
        if first_forcing is None:
            first_forcing = (ks, outside[0][0])
        h.update(('%s|nz=%d|outside=%s;' % (ks, len(nz), outside)).encode())
    assert count == 14 and non_binomial == 14
    print('RESULT: QDF_R_R1_NON_EQUAL_WEIGHT n=4 unequal_vectors=%d all_non_binomial=14 min_nonzero_terms=%d first_forcing_mult=%s first_forcing_degree=%d digest=%s' % (
        count, min_terms, first_forcing[0], first_forcing[1], h.hexdigest()))


if __name__ == '__main__':
    main()
