"""ROW-2026-0195 / cell AS-07: provenance of the count "seventy-three" (volume E, Record C2).

Five window variants of the same system, in the order printed by E §2.2:
  (1) degenerate solutions with b2 = 0 admitted, r, N in [1, 30]
  (2) r, N in [1, 35]
  (3) r, N in [1, 40]
  (4) r in [1, 30], N in [1, 73]
  (5) r in [1, 73], N in [1, 30]
E reports the counts 50, 60, 78, 82, 96 and states that none of them equals 73.

Exact integer enumeration. Deterministic output; no RNG, no clock, no network.
"""
import hashlib
import sys

TOTAL = 98

VARIANTS = [
    ('b2=0_admitted_r30_N30', 30, 30, True),
    ('r35_N35', 35, 35, False),
    ('r40_N40', 40, 40, False),
    ('r30_N73', 30, 73, False),
    ('r73_N30', 73, 30, False),
]


def solve(rmax, nmax, admit_b2_zero=False):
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


def main():
    counts = []
    for name, rmax, nmax, adm in VARIANTS:
        sols = solve(rmax, nmax, adm)
        counts.append(len(sols))
        print('%-24s count=%d list_sha256=%s'
              % (name, len(sols),
                 hashlib.sha256(('\n'.join('b2=%d b3=%d r=%d N=%d' % s
                                           for s in sols)).encode()).hexdigest()))
    print('C2_COUNTS=' + ','.join(str(c) for c in counts))
    print('SEVENTY_THREE_PRESENT=' + ('yes' if 73 in counts else 'no'))
    if counts == [50, 60, 78, 82, 96] and 73 not in counts:
        print('VERDICT=record C2 reproduces: five counts as printed, none of them 73')
    else:
        print('VERDICT=record C2 does not reproduce')
    return 0


if __name__ == '__main__':
    sys.exit(main())
