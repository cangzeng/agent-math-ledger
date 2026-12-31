#!/usr/bin/env python3
"""Bounded calibration for QDF-Q O-1 (non-equal-multiplicity grids).

On the four 4th roots of unity compares the equal-multiplicity grid k=(2,2,2,2)
with every non-equal multiplicity vector of total multiplicity 7 (entries 1 or 2).
Builds Q(t)=prod (t-zeta_j)^{k_j} over Q(i), checks residue support, and computes
the exact determinant of the confluent Hermite evaluation matrix on the first
M = sum(k_j) consecutive powers.  The equal grid is block diagonal by residue
class; every boundary vector leaks into several residue classes while remaining
full row rank.  Finite calibration only; not a proof of the O-1/Y-2 Schur-block
classification.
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


def ginv(a):
    den = a[0] * a[0] + a[1] * a[1]
    return (Fraction(a[0], den), Fraction(-a[1], den))


def gpow(a, e):
    r = (1, 0)
    for _ in range(e):
        r = gmul(r, a)
    return r


def pmul_g(a, b):
    out = [(Fraction(0), Fraction(0))] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] = gadd(out[i + j], gmul(x, y))
    return out


def Q_poly(roots, ks):
    Q = [(Fraction(1), Fraction(0))]
    for root, k in zip(roots, ks):
        for _ in range(k):
            Q = pmul_g(Q, [gsub((Fraction(0), Fraction(0)), root), (Fraction(1), Fraction(0))])
    return Q


def hermite_det(roots, ks):
    """Rows: D^r (x^k) at node root, r=0..k_j-1; cols k=0..M-1."""
    rows = []
    for root, mult in zip(roots, ks):
        for r in range(mult):
            row = []
            for k in range(sum(ks)):
                if k < r:
                    val = (0, 0)
                else:
                    coeff = 1
                    for t in range(r):
                        coeff *= (k - t)
                    # exact power in Q(i)
                    p = gpow(root, k - r)
                    val = (p[0] * coeff, p[1] * coeff)
                row.append(val)
            rows.append(row)
    n = len(rows)
    A = [[(Fraction(re), Fraction(im)) for re, im in row] for row in rows]
    det = (Fraction(1), Fraction(0))
    for c in range(n):
        piv = None
        for r in range(c, n):
            if A[r][c] != (0, 0):
                piv = r
                break
        if piv is None:
            return (Fraction(0), Fraction(0))
        if piv != c:
            A[c], A[piv] = A[piv], A[c]
            det = gmul(det, (-1, 0))
        pv = A[c][c]
        det = gmul(det, pv)
        inv = ginv(pv)
        for r in range(c + 1, n):
            if A[r][c] != (0, 0):
                fac = gmul(A[r][c], inv)
                for j in range(c, n):
                    A[r][j] = (A[r][j][0] - gmul(fac, A[c][j])[0],
                               A[r][j][1] - gmul(fac, A[c][j])[1])
    return det


def main():
    roots = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    # equal k=2
    Qeq = Q_poly(roots, (2, 2, 2, 2))
    res_eq = sorted({i % 4 for i, c in enumerate(Qeq) if c != (0, 0)})
    det_eq = hermite_det(roots, (2, 2, 2, 2))
    assert res_eq == [0] and det_eq != (0, 0)
    boundary = [(2, 2, 2, 1), (2, 2, 1, 2), (2, 1, 2, 2), (1, 2, 2, 2)]
    h = hashlib.sha256()
    for ks in boundary:
        Q = Q_poly(roots, ks)
        res = sorted({i % 4 for i, c in enumerate(Q) if c != (0, 0)})
        det = hermite_det(roots, ks)
        assert len(res) >= 2 and det != (0, 0), (ks, res, det)
        h.update(('%s|%s|%s;' % (ks, res, det)).encode())
    print('RESULT: QDF_Q_O1_NON_EQUAL_BOUNDARY equal_k2_residue_classes=0 equal_det_nonzero=1 boundary_vectors=4 boundary_min_residue_classes=2 boundary_all_det_nonzero=1 digest=%s' % h.hexdigest())


if __name__ == '__main__':
    main()
