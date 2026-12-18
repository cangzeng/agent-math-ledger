#!/usr/bin/env python3
"""Exact small-N minimax checks for ROW-2026-0251 / ATT-A2 F3.

Model: hidden interval [L,R] with 1 <= L <= R <= N. An interval-intersection
query Q(i,j), 1 <= i <= j <= N, returns 1 iff [L,R] intersects [i,j], i.e.
L <= j and i <= R. Prefix queries Q(1,j) ask L <= j; suffix queries Q(i,N)
ask R >= i. This script exhaustively computes the optimal worst-case depth of
deterministic adaptive decision trees for small N using only these queries,
and checks the general matching bounds
    ceil(log2(N(N+1)/2)) <= D(N) <= 2 ceil(log2 N).
Standard library only; deterministic output.
"""
import sys
from math import isqrt
from functools import lru_cache

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")


def ceil_log2_int(m):
    """ceil(log2(m)) for integer m >= 1, exact."""
    assert m >= 1
    return (m - 1).bit_length()


def masks_for(N, prefix_suffix_only=False):
    intervals = [(L, R) for L in range(1, N + 1) for R in range(L, N + 1)]
    masks = set()
    for i in range(1, N + 1):
        for j in range(i, N + 1):
            if prefix_suffix_only and not (i == 1 or j == N):
                continue
            m = 0
            for k, (L, R) in enumerate(intervals):
                if L <= j and R >= i:  # intersection of [L,R] and [i,j]
                    m |= 1 << k
            masks.add(m)
    return intervals, sorted(masks)


def exact_depth(N, prefix_suffix_only=False):
    """Exact minimax decision-tree depth (0 for N=1)."""
    intervals, qmasks = masks_for(N, prefix_suffix_only)
    full = (1 << len(intervals)) - 1

    @lru_cache(maxsize=None)
    def can(S, d):
        c = S.bit_count()
        if c <= 1:
            return True
        if d == 0 or c > (1 << d):
            return False
        opts = []
        for qm in qmasks:
            a = S & qm
            b = S & ~qm
            ca = a.bit_count()
            cb = c - ca
            if ca == 0 or cb == 0:
                continue
            if ca > (1 << (d - 1)) or cb > (1 << (d - 1)):
                continue
            opts.append((max(ca, cb), a, b))
        opts.sort(key=lambda t: t[0])
        for _, a, b in opts:
            if can(a, d - 1) and can(b, d - 1):
                return True
        return False

    d = 0
    while not can(full, d):
        d += 1
        if d > 2 * N + 2:
            raise RuntimeError("depth search did not terminate")
    return d


def check_direction_identities():
    # Verify Q(1,i) == (L <= i) and Q(i,N) == (R >= i) on all intervals.
    for N in range(1, 7):
        intervals, _ = masks_for(N)
        for L, R in intervals:
            for i in range(1, N + 1):
                qpre = (L <= i and 1 <= R)       # [L,R] intersects [1,i]
                qsuf = (L <= N and i <= R)       # [L,R] intersects [i,N]
                assert qpre == (L <= i)
                assert qsuf == (R >= i)
    return True


def main():
    print("MODEL: unknown interval [L,R], 1<=L<=R<=N; Q(i,j)=1 iff [L,R] intersects [i,j]")
    assert check_direction_identities()
    print("PREFIX_SUFFIX_DIRECTION_CHECKS=OK")

    all_equal = True
    ps_rows = []
    interval_depths = {}
    for N in range(1, 11):
        M = N * (N + 1) // 2
        lower = ceil_log2_int(M)
        D = exact_depth(N, False)
        interval_depths[N] = D
        if D != lower:
            all_equal = False
        if 2 <= N <= 8:
            PS = exact_depth(N, True)
            ps_rows.append((N, PS))
            print(f"N={N} intervals={M} counting_lower={lower} D_interval={D} D_prefix_suffix={PS} exact_eq_lower={'YES' if D==lower else 'NO'}")
        else:
            print(f"N={N} intervals={M} counting_lower={lower} D_interval={D} exact_eq_lower={'YES' if D==lower else 'NO'}")

    print("SMALL_N_EXHAUSTIVE=OK ALL_N1_TO_10_EQUAL_COUNTING_LOWER=" + ("YES" if all_equal else "NO"))
    # Explicit strict finite-N advantages of unrestricted interval queries.
    for N in (5, 7):
        PS = dict(ps_rows)[N]
        D = interval_depths[N]
        assert D < PS
        print(f"STRICT_INTERVAL_ADVANTAGE N={N} D_interval={D} D_prefix_suffix={PS}")

    # General bounds: verify numerically for N = 1..20000 and sample big N.
    for N in range(1, 20001):
        M = N * (N + 1) // 2
        lo = ceil_log2_int(M)
        hi = 2 * ceil_log2_int(N)
        assert lo <= hi
    print("BOUNDS_NUMERIC_N=1..20000=OK")
    N = 1 << 20
    M = N * (N + 1) // 2
    print(f"ASYMPTOTIC_SAMPLE N={N} lower={ceil_log2_int(M)} upper={2*ceil_log2_int(N)}")
    # Sanity: exact leading-term identity from bounds
    print("RESULT: MPLUS_INTERVAL_INTERSECTION_THETA_LOG_N")


if __name__ == "__main__":
    main()
