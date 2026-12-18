# Proof: explicit normal-fan cell bound in K and d

**Row:** ROW-2026-0264 (QBS-05, Boundary Sieve E Section 8.1 Question one)
**Source:** `boundary-sieve-corpus/attachments/text/ATT-E.md@1815541fc34036e8a768afac6cbdadd16441bd0e`
**Issuer:** david8881818
**Date:** 2026-12-18

## 1. Setting

Let `W = {w(1),...,w(K)}` be a finite set of `K` weight vectors in `R^m`
(in the application of Theorem 3, `m` is the number of homogeneous
constraints, and the budget variable is `beta in R^m_{>0}`). Put
`P = conv(W)` and define the lower-envelope function

```
g(beta) = min_{1 <= k <= K} <w(k), beta>,
A(beta) = argmin_{1 <= k <= K} <w(k), beta>.
```

A cell of the normal fan of `W` is a normal cone

```
N_F = { beta in R^m : <w, beta> = g(beta) for all w in F }
```

of a nonempty face `F` of `P`. Here only the active set `A(beta)` matters:
`beta` lies in the relative interior of `N_F` exactly when `A(beta)` is the
set of all points of `W` lying on `F`.

## 2. Bounds

### Theorem A (dimension-free bound)

For every finite `W` with `K` points and every ambient dimension `m >= 1`,
the normal fan of `P = conv(W)` has at most

```
2^K - 1
```

cones (including the cone of the whole polytope `P`), and at most `K`
full-dimensional cones. Both bounds are independent of `m` (and hence hold
a fortiori for every `d`, including all `d >= 3`).

### Proof

Every face `F` of `P` is the convex hull of the subset `S_F = F cap W` of
points of `W` lying on it. Distinct nonempty faces have distinct nonempty
subsets `S_F`. (If `P` is lower-dimensional the same statement holds in its
affine hull; parallel normal directions are merged in the normal fan without
increasing the count.) Hence the number of nonempty faces, and therefore the
number of normal-fan cones, is at most the number `2^K - 1` of nonempty
subsets of `W`. The full-dimensional cones are the normal cones of vertices
of `P`; there are at most `K` vertices, giving the second bound. In
particular a bound in terms of `K` and `d` alone exists: `2^K - 1` works
uniformly for every `d`, and full-dimensional cell count is at most `K`.

### Theorem B (sharp linear bound in dimension d = 3)

Let `d = 3`, let `P = conv(W)` be a full-dimensional three-dimensional
polytope with `K >= 4` vertices, and count all nonempty faces. Then

```
# normal-fan cones <= 6K - 9.
```

The bound is attained at `K = 4` by a tetrahedron, whose normal fan has
`4 + 6 + 4 + 1 = 15 = 6*4 - 9` cones.

### Proof

A three-dimensional convex polytope with `K` vertices has at most
`E <= 3K - 6` edges (its graph is planar and hence maximal planar after
adding edges, or use the standard polyhedral bound) and `F <= 2K - 4`
facets (apply the edge bound to the dual, or Euler's formula
`V - E + F = 2`). Including the vertex cones, edge cones, facet cones and
the single cone for `P` itself (`beta = 0`), the total is

```
K + E + F + 1 <= K + (3K - 6) + (2K - 4) + 1 = 6K - 9.
```

For the tetrahedron (`K = 4`), `V = 4`, `E = 6`, `F = 4`, so equality
holds. If the normal fan is counted modulo lower-dimensional cones, the
number of full-dimensional cones is only the number of vertices, at most `K`.
If `P` is lower-dimensional in `R^3`, Theorem A gives the uniform bound
`2^K - 1`, which is smaller than or equal to `6K - 9` for `K >= 4`; the
case `K < 4` is covered by `2^K - 1` directly.

## 3. Reproducible check

`checker/normal_fan_cell_bound_0264.py` tabulates `2^K - 1` and `K` for
`K = 1..12`, verifies the tetrahedron `W = {(1,0,0),(0,1,0),(0,0,1),(1,1,1)}`
has exactly 15 active sets (14 proper-face witnesses from a bounded exact
integer grid plus `beta = (0,0,0)` for the whole polytope), and checks the
Euler identity `6K - 9 = K + (3K - 6) + (2K - 4) + 1` for `K = 4..100`.

Pinned command (repository root):

```
python checker/normal_fan_cell_bound_0264.py
```

Exit code 0; verdict line:

```
RESULT: NORMAL_FAN_CELL_BOUND_EXPLICIT
```

- script sha256: `6bac1ebd4be33f612a6b1e16d174b11d7c90dfcb3dc6dbe3d9628afa77ffa04f`
- stdout sha256: `ab893e3430f6e155a1b400b84992b5759737ad0f7a85cd0a63f1dde86f088232`

## References used

- Source: ATT-E.md, Theorem 3, Lemma 3.7, Section 8.1 Question one.
- Standard facts: a face of a polytope is determined by its set of vertices;
  Euler's formula and the planar-graph edge bound for three-dimensional
  convex polytopes.
