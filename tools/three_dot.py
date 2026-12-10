#!/usr/bin/env python3
"""Recompute the three-dot torus ledger of Constraint Failure Boundary D (Chapter 7).

The volume states the rule and its exact reading for the 15 x 15 torus:

  variables  x_{i,j} in GF(2), (i,j) on a torus  Z_N x Z_N
  local rule x_{i,j} + x_{i+1,j} + x_{i,j+1} = 0          (the L-shaped three-cell condition)
  N = 15:  225 variables, constraint rank 211, solution-space dimension 14
           the binary map x -> (x_{0,0}, x_{a,0}) has rank 2 for a = 1..7
           the ternary functional x_{0,0} + x_{a,0} + x_{0,a} vanishes identically
           on the solution space if and only if a in {1, 2, 4}

This is the passage ROW-2026-0024 cites as D:OP-2 and that the row itself does not
carry. Reading it out of the volume is the only way the numbers can be recomputed:
without the rule there is nothing to build, which is why the row sat at `data`.

What it does NOT decide: the row's own extension (N in {65, ..., 127}, the orbit
decomposition and the factor tables). Those are separate quantities the row names but
does not define; the tool refuses to print them rather than guess.

Usage:
  python tools/three_dot.py                 # N = 15, the volume's registered reading
  python tools/three_dot.py --N 65          # same rule, larger torus (cost grows as N^3)
  python tools/three_dot.py --scan          # the six N the slot names, one line each
  python tools/three_dot.py --selftest      # a wrong rule must not reproduce 211/14
Exit 0 only when the recomputation matches the declared reading.
"""
import sys
import time

DECLARED = {"rank": 211, "dim": 14, "binary_all": 7, "ternary_set": (1, 2, 4)}
# the six tori the slot names, plus the small ones that pin down the pattern
SLOT_N = (65, 81, 91, 105, 117, 127)
SCAN = (3, 6, 9, 12, 15, 18, 21, 27, 45, 63) + SLOT_N + (99,)


def idx(i, j, n):
    return (i % n) * n + (j % n)


def constraint_rows(n, rule="L"):
    """One row per cell; bit j set means variable j appears in the constraint."""
    rows = []
    for i in range(n):
        for j in range(n):
            m = (1 << idx(i, j, n))
            if rule == "L":
                m |= (1 << idx(i + 1, j, n)) | (1 << idx(i, j + 1, n))
            elif rule == "BAD":          # selftest: drop the second neighbour
                m |= (1 << idx(i + 1, j, n))
            rows.append(m)
    return rows


def basis_of(rows):
    """Row-space basis over GF(2), highest-set-bit pivots, as (pivot, vector)."""
    basis = {}
    for r in rows:
        cur = r
        while cur:
            p = cur.bit_length() - 1
            if p in basis:
                cur ^= basis[p]
            else:
                basis[p] = cur
                break
    return basis


def in_span(basis, vec):
    cur = vec
    while cur:
        p = cur.bit_length() - 1
        if p not in basis:
            return False
        cur ^= basis[p]
    return True


def rank_of(basis):
    return len(basis)


def scan():
    """One line per N the slot names. No verdict: this is a survey, not a receipt."""
    print("N vars rank dim binary_rank2_rows ternary_vanish(a<=7) powers_of_two")
    for n in SCAN:
        rows = constraint_rows(n, "L")
        basis = basis_of(rows)
        rank = rank_of(basis)
        dim = n * n - rank

        def point(a, b, n=n):
            return 1 << idx(a, b, n)

        binary_ok = 0
        for a in range(1, 8):
            p1, p2 = point(0, 0), point(a, 0)
            dep = in_span(basis, p1) or in_span(basis, p2) or in_span(basis, p1 ^ p2)
            binary_ok += 0 if dep else 1
        vanish = [a for a in range(1, n)
                  if in_span(basis, point(0, 0) ^ point(a, 0) ^ point(0, a))]
        vanish7 = [a for a in vanish if a <= 7]
        pow2 = [a for a in vanish if a and (a & (a - 1)) == 0]
        print("%d %d %d %d %d %s %s" % (n, n * n, rank, dim, binary_ok, vanish7, pow2))
    return 0


def main(argv):
    if "--scan" in argv:
        return scan()
    n = 15
    selftest = "--selftest" in argv
    if "--N" in argv:
        n = int(argv[argv.index("--N") + 1])
    t0 = time.time()
    rows = constraint_rows(n, "BAD" if selftest else "L")
    basis = basis_of(rows)
    rank = rank_of(basis)
    dim = n * n - rank

    def point(a, b):
        return 1 << idx(a, b, n)

    binary_ok = 0
    for a in range(1, 8):
        p1, p2 = point(0, 0), point(a, 0)
        # rank of the pair on the kernel: 2 unless some non-zero combination of the
        # two functionals lies in the row space
        dep = in_span(basis, p1) or in_span(basis, p2) or in_span(basis, p1 ^ p2)
        binary_ok += 0 if dep else 1

    vanish = [a for a in range(1, n)
              if in_span(basis, point(0, 0) ^ point(a, 0) ^ point(0, a))]
    vanish7 = [a for a in vanish if a <= 7]
    secs = time.time() - t0

    print("rule rule=%s N=%d vars=%d constraints=%d" % ("BAD" if selftest else "L", n, n * n, len(rows)))
    print("rank=%d dim=%d seconds=%.1f" % (rank, dim, secs))
    print("binary_rank2_rows=%d of 7" % binary_ok)
    print("ternary_vanish(a<=7)=%s" % (vanish7,))
    print("ternary_vanish(all a)=%s" % (vanish[:8],))

    ok = (n == 15 and rank == DECLARED["rank"] and dim == DECLARED["dim"]
          and binary_ok == DECLARED["binary_all"]
          and tuple(vanish7) == DECLARED["ternary_set"])
    print("VERDICT %s rank=%d dim=%d binary=%d ternary(a<=7)=%s"
          % ("RECEIPT_OK" if ok else "REFUTES",
             rank, dim, binary_ok, vanish7))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
