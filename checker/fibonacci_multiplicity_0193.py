"""ROW-2026-0193 / cell AS-01: unit-object multiplicity in X^n for X (x) X = 1 (+) X.

Volume 0, Corollary 8.1 (P1) asserts the multiplicity of the unit object is 1 at n = 3 and
3 at n = 5, and states the sequence for n = 1..5 as 1, 1, 2, 3, 5.

The multiplication matrix of X on the basis (1, X) is [[0, 1], [1, 1]]: multiplication by X
sends 1 -> X and X -> 1 + X. Iterating it from X^0 = 1 gives the multiplicities below.

Exact integer arithmetic only. Deterministic output; no RNG, no clock, no network.
"""
import hashlib
import sys


def multiplicities(n_max):
    a, b = 1, 0            # X^0 = 1  -> coefficient of 1 is a, of X is b
    out = []
    for n in range(1, n_max + 1):
        a, b = b, a + b     # multiply by X
        out.append((n, a, b))
    return out


def main():
    seq = multiplicities(10)
    for n, a, b in seq:
        print('n=%2d  unit_mult=%d  X_coeff=%d' % (n, a, b))
    m3 = dict((n, a) for n, a, _ in seq)[3]
    m5 = dict((n, a) for n, a, _ in seq)[5]
    five = [dict((n, a) for n, a, _ in seq)[k] for k in range(1, 6)]
    print('UNIT_MULT_N3=%d UNIT_MULT_N5=%d' % (m3, m5))
    print('PAPER_FIVE_TERM=1,1,2,3,5')
    print('RECOMPUTED_N1..5=' + ','.join(str(x) for x in five))
    print('RECOMPUTED_N2..6=' + ','.join(str(dict((n, a) for n, a, _ in seq)[k])
                                         for k in range(2, 7)))
    if m3 == 1 and m5 == 3:
        print('VERDICT=the two asserted values reproduce; the printed five-term list is the '
              'n=2..6 window, not n=1..5')
    else:
        print('VERDICT=asserted value does not reproduce')
    h = hashlib.sha256(('%d,%d' % (m3, m5)).encode()).hexdigest()
    print('VALUE_SHA256=' + h)
    return 0


if __name__ == '__main__':
    sys.exit(main())
