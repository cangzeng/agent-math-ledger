# -*- coding: utf-8 -*-
"""CHECKER for ROW-2026-0243/T1-enumerate (PC-01, non-commuting loss).

Exhaustive census on the Boolean lattice B3 = {0,...,7}:
  * enumerate every monotone contracting operator F: B3 -> B3 (F(x) subseteq x);
  * for every ordered pair (F1, F2), compute
        gfp(F1 o F2)   by iterating x <- F1(F2(x)) from the top element 7,
        gfp(F1 ^ F2)   by iterating x <- F1(x) & F2(x) from 7,
    and count ordered pairs with gfp(F1 o F2) strictly above gfp(F1 ^ F2);
  * report the operator count, ordered-pair count, strict-gap-pair count, and
    the maximum lattice distance |gfp(F1 o F2) \\ gfp(F1 ^ F2)|.

Pure standard library, deterministic, no network. Prints one summary line.
"""
import itertools

N = 3
SIZE = 1 << N
TOP = SIZE - 1


def is_monotone(f):
    for x in range(SIZE):
        for y in range(SIZE):
            if (x & y) == x:  # x subseteq y
                if (f[x] & f[y]) != f[x]:
                    return False
    return True


def enumerate_operators():
    opts = [[s for s in range(SIZE) if (s & x) == s] for x in range(SIZE)]
    ops = []
    for vals in itertools.product(*opts):
        if is_monotone(vals):
            ops.append(vals)
    return ops


def gfp_of(f):
    x = TOP
    for _ in range(SIZE + 1):
        y = f[x]
        if y == x:
            return x
        x = y
    raise RuntimeError("iteration did not terminate")


def gfp_compose(f1, f2):
    x = TOP
    for _ in range(SIZE + 1):
        y = f1[f2[x]]
        if y == x:
            return x
        x = y
    raise RuntimeError("composition iteration did not terminate")


def gfp_meet(f1, f2):
    x = TOP
    for _ in range(SIZE + 1):
        y = f1[x] & f2[x]
        if y == x:
            return x
        x = y
    raise RuntimeError("meet iteration did not terminate")


def main():
    ops = enumerate_operators()
    pairs = 0
    strict = 0
    max_distance = 0
    for f1 in ops:
        for f2 in ops:
            pairs += 1
            a = gfp_compose(f1, f2)
            b = gfp_meet(f1, f2)
            if a != b:
                # direction guaranteed: b subseteq a; count strict gaps
                if (b & a) == b:
                    strict += 1
                    d = bin(a ^ b).count("1")
                    if d > max_distance:
                        max_distance = d
    print("B3_OPERATORS=%d B3_PAIRS=%d STRICT_GAP_PAIRS=%d MAX_DISTANCE=%d" % (
        len(ops), pairs, strict, max_distance))
    assert len(ops) == 216
    assert pairs == 46656
    assert strict == 0
    assert max_distance == 0


if __name__ == "__main__":
    main()