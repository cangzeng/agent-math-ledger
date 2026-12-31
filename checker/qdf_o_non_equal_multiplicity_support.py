#!/usr/bin/env python3
"""Bounded calibration for QDF-O O-3 (zero geometry for non-equal-multiplicity grids).

On the four 4th roots of unity, computes Q(t) = prod_j (t - zeta_j)^{k_j}
exactly in Q(i) for every multiplicity vector k_j in {1,2}.  The equal case
k=(2,2,2,2) has nonzero coefficients only in residue class 0 mod 4; every
unequal vector spreads across at least two residue classes, calibrating the
failure of residue-class block diagonality stated in O-3.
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


def pmul_g(a, b):
    out = [(Fraction(0), Fraction(0))] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] = gadd(out[i + j], gmul(x, y))
    return out


def ppow_linear(root, k):
    p = [(Fraction(1), Fraction(0))]
    for _ in range(k):
        p = pmul_g(p, [gsub((Fraction(0), Fraction(0)), root), (Fraction(1), Fraction(0))])
    return p


def main():
    roots = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    equal_res = None
    unequal_counts = {}
    min_residues = 99
    max_residues = 0
    total_non_equal = 0
    h = hashlib.sha256()
    for ks in product((1, 2), repeat=4):
        Q = [(Fraction(1), Fraction(0))]
        for root, k in zip(roots, ks):
            Q = pmul_g(Q, ppow_linear(root, k))
        residues = sorted({i % 4 for i, c in enumerate(Q) if c != (0, 0)})
        if all(k == ks[0] for k in ks):
            equal_res = residues
        else:
            total_non_equal += 1
            unequal_counts[len(residues)] = unequal_counts.get(len(residues), 0) + 1
            min_residues = min(min_residues, len(residues))
            max_residues = max(max_residues, len(residues))
            h.update(('%s|%s;' % (ks, residues)).encode())
    assert equal_res == [0], equal_res
    assert total_non_equal == 14 and min_residues >= 2
    print('RESULT: QDF_O_O3_NON_EQUAL_MULT n=4 unequal_vectors=%d equal_residues=%s min_nonzero_residue_classes=%d max=%d distribution=%s digest=%s' % (
        total_non_equal, ','.join(map(str, equal_res)), min_residues, max_residues,
        ','.join('%d:%d' % (k, unequal_counts[k]) for k in sorted(unequal_counts)),
        h.hexdigest()))


if __name__ == '__main__':
    main()
