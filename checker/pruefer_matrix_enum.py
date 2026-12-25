#!/usr/bin/env python3
"""pruefer_matrix_enum.py -- deterministic pilot enumerator for ROW-2026-0209.

Enumerates 2x2 integer matrices M with entries in [-B, B] whose characteristic
polynomial splits over Z into two distinct linear factors x-lambda_i with
|lambda_i| >= 1, and which are NOT GL_2(Z)-similar to a diagonal matrix.
This is the class pinned in proposals/formalization-ROW-2026-0209-T1-search.json
(integral-lattice reading of "non-diagonalisable").  Over Q such a matrix is
diagonalisable because the eigenvalues are distinct; the useful obstruction is
the absence of a unimodular eigenbasis.

Output is one deterministic line:
  PRUEFER_ENUM r=2 bound=<B> count=<N> list_sha256=<sha256 of canonical list>
where the canonical list is UTF-8 JSON of the sorted matrices [[a,b],[c,d]].
No network, no randomness, no writes.
"""
import argparse
import hashlib
import json
import sys
from itertools import product
from math import gcd, isqrt


def _eigs2(a, b, c, d):
    tr = a + d
    det = a * d - b * c
    disc = tr * tr - 4 * det
    if disc <= 0:
        return None
    s = isqrt(disc)
    if s * s != disc or (tr + s) % 2 != 0:
        return None
    l1 = (tr + s) // 2
    l2 = (tr - s) // 2
    if l1 == l2:
        return None
    return tuple(sorted((l1, l2)))


def _primitive_kernel(a, b, c, d, lam):
    # Rows of M - lam I are (a-lam, b) and (c, d-lam).  Since lam is a simple
    # integer eigenvalue this 2x2 matrix has rank 1, so one nonzero row gives
    # a primitive integer kernel vector.
    rows = ((a - lam, b), (c, d - lam))
    for u, v in rows:
        if u != 0 or v != 0:
            x, y = v, -u
            g = gcd(abs(x), abs(y))
            return (x // g, y // g)
    raise ValueError('zero row pair for simple eigenvalue %d' % lam)


def _integrally_diagonalisable(a, b, c, d, l1, l2):
    u1, v1 = _primitive_kernel(a, b, c, d, l1)
    u2, v2 = _primitive_kernel(a, b, c, d, l2)
    return abs(u1 * v2 - u2 * v1) == 1


def enumerate_matrices(bound):
    if bound < 1:
        raise ValueError('bound must be >= 1')
    out = []
    for a, b, c, d in product(range(-bound, bound + 1), repeat=4):
        eigs = _eigs2(a, b, c, d)
        if eigs is None:
            continue
        l1, l2 = eigs
        if abs(l1) < 1 or abs(l2) < 1:
            continue
        if _integrally_diagonalisable(a, b, c, d, l1, l2):
            continue
        out.append([[a, b], [c, d]])
    out.sort()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description='pilot enumerator for ROW-2026-0209 T1-search')
    ap.add_argument('--r', type=int, default=2)
    ap.add_argument('--bound', type=int, default=2)
    args = ap.parse_args(argv)
    if args.r != 2:
        ap.error('pilot enumerator supports --r 2 only')
    mats = enumerate_matrices(args.bound)
    canonical = json.dumps(mats, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    digest = hashlib.sha256(canonical).hexdigest()
    print('PRUEFER_ENUM r=2 bound=%d count=%d list_sha256=%s' % (args.bound, len(mats), digest))
    return 0


if __name__ == '__main__':
    sys.exit(main())