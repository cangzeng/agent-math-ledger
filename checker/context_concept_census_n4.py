#!/usr/bin/env python3
"""Finite census for formal-context concept numbers on n x n Boolean contexts, n <= 4.

Two independent algorithms are run on every context:
  A. count distinct intersections of the n attribute support masks (closed object sets);
  B. enumerate all 2^n object subsets and apply the Galois closure A -> A''.
The script prints the exact distributions and checks the invariants cited in the
Multi-Order Ledger corpus (ATT-03, ATT-06, ATT-07).  Stdlib only; deterministic.
"""
from collections import Counter
from itertools import product
import sys

EXPECTED = {
    1: {1: 1, 2: 1},
    2: {1: 1, 2: 9, 3: 4, 4: 2},
    3: {1: 1, 2: 49, 3: 144, 4: 198, 5: 78, 6: 36, 8: 6},
    4: {1: 1, 2: 225, 3: 2500, 4: 9650, 5: 15864,
        6: 17640, 7: 8784, 8: 6936, 9: 2304, 10: 1320,
        12: 288, 16: 24},
}


def count_route_a(cols, n):
    allmask = (1 << n) - 1
    seen = {allmask}
    for c in cols:
        seen |= {s & c for s in tuple(seen)}
    return len(seen)


def count_route_b(cols, n):
    allmask = (1 << n) - 1
    closed = set()
    for a in range(1 << n):
        attrs = [j for j, c in enumerate(cols) if (a & ~c) == 0]
        if not attrs:
            a_star = allmask
        else:
            a_star = allmask
            for j in attrs:
                a_star &= cols[j]
        closed.add(a_star)
    return len(closed)


def census(n):
    dist = Counter()
    total = 0
    for cols in product(range(1 << n), repeat=n):
        total += 1
        ca = count_route_a(cols, n)
        cb = count_route_b(cols, n)
        if ca != cb:
            raise AssertionError("route mismatch n=%d cols=%r A=%d B=%d" % (n, cols, ca, cb))
        dist[ca] += 1
    return total, dict(sorted(dist.items()))


def main():
    for n in (1, 2, 3, 4):
        total, dist = census(n)
        if total != (1 << n) ** n:
            raise AssertionError("total mismatch n=%d: %d" % (n, total))
        if dist != EXPECTED[n]:
            raise AssertionError("distribution mismatch n=%d: %r" % (n, dist))
        print("n=%d total=%d dist=%s" % (n, total, dist))

    t4, d4 = census(4)
    if t4 != 65536 or sum(d4.values()) != 65536:
        raise AssertionError("n=4 total check failed")
    if [k for k in range(1, 17) if k not in d4] != [11, 13, 14, 15]:
        raise AssertionError("n=4 empty buckets mismatch")
    if d4[6] != 17640 or d4[7] != 8784:
        raise AssertionError("n=4 peak bucket mismatch")
    if d4[12] != 288 or 3 * (1 << 2) != 12:
        raise AssertionError("n=4 near-top bucket mismatch")
    if d4[16] != 24 or d4[1] != 1:
        raise AssertionError("n=4 endpoint bucket mismatch")
    print("CHECK n=4 empty={11,13,14,15} peak=(6:%d,7:%d) near_top=(12:%d) max=(16:%d)"
          % (d4[6], d4[7], d4[12], d4[16]))
    print("RESULT: MOL_N4_CONTEXT_CENSUS_PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())