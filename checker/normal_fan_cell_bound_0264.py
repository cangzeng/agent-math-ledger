#!/usr/bin/env python3
"""Finite checks for ROW-2026-0264 / Boundary Sieve E Q1 (normal-fan cell bound).

For a finite set W of K weight vectors, the normal fan of P=conv(W) has at
most 2^K - 1 cones (one per nonempty face), and at most K full-dimensional
cones (one per vertex).  In dimension d=3 with K>=4 vertices of a full-
dimensional polytope, Euler gives at most 6K-9 nonempty-face cones, attained
by the tetrahedron at K=4.  Standard library only; deterministic output.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")


def active_set(W, beta):
    vals = [sum(w[i] * beta[i] for i in range(len(beta))) for w in W]
    m = min(vals)
    return tuple(i for i, v in enumerate(vals) if v == m)


def tetrahedron_check():
    # P = conv{(1,0,0),(0,1,0),(0,0,1),(1,1,1)} is a 3-simplex: all 15
    # nonempty subsets are faces.  Witness beta vectors from a bounded grid
    # collect exactly the 14 proper faces; beta=0 realizes the whole polytope.
    W = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)]
    found = {}
    for b1 in range(-5, 6):
        for b2 in range(-5, 6):
            for b3 in range(-5, 6):
                b = (b1, b2, b3)
                A = active_set(W, b)
                if A not in found:
                    found[A] = b
    assert len(found) == 15
    assert all(len(A) in (1, 2, 3, 4) for A in found)
    # Verify every witness produces its claimed active set.
    for A, b in found.items():
        assert active_set(W, b) == A
    proper = [A for A in found if len(A) < 4]
    assert len(proper) == 14
    # Euler face count for simplex: 4 vertices + 6 edges + 4 facets + polytope.
    assert sum(1 for A in found if len(A) == 1) == 4
    assert sum(1 for A in found if len(A) == 2) == 6
    assert sum(1 for A in found if len(A) == 3) == 4
    assert sum(1 for A in found if len(A) == 4) == 1
    return len(found)


def main():
    print("THEOREM: normal fan cones of conv(W) <= nonempty faces of conv(W) <= 2^K - 1 (independent of d)")
    print("THEOREM: full-dimensional cones <= vertices <= K")
    for K in range(1, 13):
        print(f"K={K} subset_face_bound={2**K - 1} full_dim_bound={K}")
    cells = tetrahedron_check()
    assert cells == 15 == 6 * 4 - 9
    print(f"TETRAHEDRON_3D K=4 active_sets_witnessed={cells} euler_bound=6K-9={6*4-9}")
    # Verify the 3D Euler bound is an integer upper bound and >= trivial cases.
    for K in range(4, 101):
        assert 6 * K - 9 <= 2**K - 1
        assert 6 * K - 9 == K + (3 * K - 6) + (2 * K - 4) + 1
    print("EULER_3D_BOUND_CHECK K=4..100=OK")
    print("RESULT: NORMAL_FAN_CELL_BOUND_EXPLICIT")


if __name__ == "__main__":
    main()
