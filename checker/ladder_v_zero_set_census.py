#!/usr/bin/env python3
"""Bounded calibration for Ladder-V V-3 (attainable zero sets over F_q^n).

Independently enumerates all 3^8 = 6561 multilinear polynomials on F_3^3,
computes each zero set as a 27-bit mask, and checks the exact distribution
reported in Proposition 6.4 / Table 6.1: 3280 distinct representable zero sets.
Finite census only; the general-n decision problem V-3 remains open.
"""
import hashlib
from itertools import product


def main():
    pts = list(product(range(3), repeat=3))
    # monomial subsets of {0,1,2}
    masks = set()
    by_size = {}
    h = hashlib.sha256()
    total = 0
    for coeffs in product(range(3), repeat=8):
        total += 1
        if all(c == 0 for c in coeffs):
            continue
        zmask = 0
        for pi, (x, y, z) in enumerate(pts):
            vars_ = (x, y, z)
            val = 0
            for mi, coeff in enumerate(coeffs):
                term = coeff
                for bit in range(3):
                    if (mi >> bit) & 1:
                        term = (term * vars_[bit]) % 3
                val = (val + term) % 3
            if val == 0:
                zmask |= (1 << pi)
        if zmask not in masks:
            masks.add(zmask)
            m = zmask.bit_count()
            by_size[m] = by_size.get(m, 0) + 1
            h.update(str(zmask).encode())
    expected = {0: 1, 4: 54, 6: 270, 7: 972, 9: 39 + 594, 10: 864, 12: 108, 13: 270, 15: 81, 19: 27}
    assert total == 6561 and len(masks) == 3280
    assert by_size == expected, (by_size, expected)
    print('RESULT: LADDER_V_V3_ZERO_SET_CENSUS n=3 q=3 functions=6561 distinct_zero_sets=3280 size_distribution=%s digest=%s' % (
        ','.join('%d:%d' % (k, by_size[k]) for k in sorted(by_size)), h.hexdigest()))


if __name__ == '__main__':
    main()
