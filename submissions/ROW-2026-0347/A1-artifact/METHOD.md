# METHOD — proof of `d(S_k) = k + 1 > k = w(S_k)` for every `k >= 2`

Write `n = 2k`. The strict-order matrix `Z = Z_{S_k}` is `n x n` over `F_2`, with rows
indexed by elements; row `x` is the characteristic vector of the strict upper set of `x`.

## 1. The rank is `k - 1`

Rows `b_j` are zero (the `b_j` are maximal). Row `a_i` is `e_{b_i} + e_{b_{i+1}}` (indices
mod `k`).

*Upper bound.* Summing the `k` rows `a_0..a_{k-1}`, each `e_{b_j}` appears exactly twice —
once from `a_j` and once from `a_{j-1}` — so the sum is `0` in `F_2`. Hence the `k` rows are
linearly dependent and `rank Z <= k - 1`.

*Lower bound.* Rows `a_0, ..., a_{k-2}` are independent. Let `I ⊆ {0, ..., k-2}` be
non-empty with `sum_{i in I} a_i = 0`. The coefficient of `e_{b_j}` in that sum is

```
[j in I] + [j - 1 in I]      (the second term is 0 when j = 0)
```

Let `j_min = min I`. Since `j_min - 1 not in I` and `j_min in I`, the coefficient of
`e_{b_{j_min}}` is `1`, so the sum is not zero. Contradiction. Hence `k - 1` independent
rows exist and `rank Z >= k - 1`.

Together with the upper bound, `rank Z = k - 1`, so

```
d(S_k) = n - rank Z = 2k - (k - 1) = k + 1.
```

The checker computes this rank directly on the bit rows; `RANK=1` for `k = 2` and `RANK=2`
for `k = 3` in the receipt are the two cases that can be checked by hand.

## 2. The width is `k`

*Lower bound.* `{b_0, ..., b_{k-1}}` is an antichain of size `k` (the `b_j` are maximal and
mutually incomparable), so `w(S_k) >= k`.

*Upper bound.* Let `A` be an antichain of size `m`.
- If `A` contains some `a_i`: then `A` contains neither `b_i` nor `b_{i+1}` (both are above
  `a_i`), so `A ⊆ {a_i} ∪ ({b_j : j ≠ i, i+1})` and `m <= 1 + (k - 2) = k - 1`.
- If `A` contains no `a_i`: then `A ⊆ {b_j}` and `m <= k`.

Hence every antichain has size at most `k`, and `w(S_k) = k`.

The exact width computation in the checker is Dilworth's theorem: `w = n - (maximum matching
of the comparability bipartite graph)`, computed by augmenting paths. It returns `W=30` for
`k = 30`, i.e. `w = k`, in agreement with the bound above.

## 3. The census conventions

`d(P) = n - rank_{F2}(Z_P)` and `w(P) = width` are exactly the definitions used by
`checker/twoboundary_census_n6.py`, whose `n <= 5` strict-excess count `266` is reproduced
here — that agreement is the evidence that the two checkers speak the same language.

To decide `d == w` the checker uses Volume K's Theorem 2.3 (`d >= w`): it searches for an
antichain of size `d` and, only if none exists, computes the width by matching. This is what
keeps the `n = 6` pass finite (130023 posets, ~90 s).

## 4. Why `S_3` is the only `2+2`-free exception at `n = 6`

Not proved here; the checker enumerates all 130023 labelled posets of order 6, filters
`d > w`, filters `2+2`-free, and tests each survivor against the three-lower/three-upper
6-cycle shape. All 120 survivors pass, and `120 = 6!/6` is the number of labelled copies of
a 6-element poset with automorphism group of order 6, which is `Aut(S_3)`. That the count
matches exactly is the content of the statement; a structural proof of "`2+2`-free and
`d > w` implies `S_3`" is not attempted.