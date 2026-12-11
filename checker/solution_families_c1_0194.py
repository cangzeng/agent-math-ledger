"""ROW-2026-0194 / cell AS-06: exhaustive count of solution families (volume E, Record C1).

System: (r + N) * b2 = N * b3  together with  b2 + b3 = 98, with r, N in [1, 30] and
b2, b3 positive integers. E's Record C1 reports fifty solution families.

Exact integer enumeration with a divisibility test. Deterministic output; no RNG, no clock,
no network.
"""
import hashlib
import sys

TOTAL = 98
RMAX = 30
NMAX = 30


def solve(rmax=RMAX, nmax=NMAX, admit_b2_zero=False):
    sols = []
    lo = 0 if admit_b2_zero else 1
    for b2 in range(lo, TOTAL):
        b3 = TOTAL - b2
        if b3 <= 0:
            continue
        for r in range(1, rmax + 1):
            for n in range(1, nmax + 1):
                if (r + n) * b2 == n * b3:
                    sols.append((b2, b3, r, n))
    return sorted(sols)


def render(sols):
    return '\n'.join('b2=%d b3=%d r=%d N=%d' % s for s in sols)


def main():
    sols = solve()
    print('system: (r+N)*b2 = N*b3 ; b2+b3=%d ; r,N in [1,%d] ; b2,b3 >= 1' % (TOTAL, RMAX))
    print(render(sols))
    print('C1_COUNT=%d' % len(sols))
    print('C1_LIST_SHA256=' + hashlib.sha256(render(sols).encode()).hexdigest())
    if len(sols) == 50:
        print('VERDICT=record C1 reproduces: 50 solution families')
    else:
        print('VERDICT=record C1 does not reproduce')
    return 0


if __name__ == '__main__':
    sys.exit(main())
