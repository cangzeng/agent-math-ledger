# Exact maximum subset-sum-separated family at d=4, B=1 is 8

**Row:** `ROW-2026-0256` — *NP4-01: ATT-K Appendix E, open problem 1 — attainable maximum at d ≥ 4, B = 1*  
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-K.md@2ef35540af608293420a36a9fbad09d1de8bc090`  
**Result:** for dimension `d = 4` and coordinate bound `B = 1`, the maximum size of a subset-sum-separated family in `{-1,0,1}^4 \ {0}` is exactly `m = 8`.

## 1. Definitions

A family `a_1,…,a_m ∈ Z^d` is subset-sum separated iff all `2^m` subset sums `∑_{i∈S} a_i` (`S ⊆ {1,…,m}`) are pairwise distinct. Equivalently, there is no nonzero `c ∈ {-1,0,1}^m` with `∑ c_i a_i = 0`: if two subsets `A,B` have equal sums, `c = 1_A − 1_B` is such a relation; conversely `c` yields equal sums of the positive and negative supports.

## 2. Exact value at d=4, B=1

There are `3^4 − 1 = 80` nonzero vectors in `{-1,0,1}^4`.

**Upper bound.** For every vector `v`, replacing `v` by `-v` preserves the separation property because it only flips the sign of coefficient `c_i` in a `{-1,0,1}`-relation. Moreover `v` and `−v` cannot both appear, since `v + (−v) = 0` is a nonzero relation equal to the empty subset sum. Hence every separated family can be sign-normalised to distinct canonical representatives with first nonzero coordinate `+1`; there are exactly `40` such vectors. An exhaustive depth-first search over all subsets of these 40 vectors, maintaining the growing set of subset sums and pruning only branches whose remaining candidate count cannot exceed the current best, visits `NODES=986539` and finds no separated family of size 9. Therefore `m ≤ 8`.

**Lower bound (explicit witness).** The following eight vectors are pairwise subset-sum separated (all 256 subset sums are distinct):

```
(0, 0, 0, 1)
(0, 0, 1, -1)
(0, 0, 1, 1)
(0, 1, -1, -1)
(1, -1, -1, -1)
(1, -1, 1, 1)
(1, 1, -1, 1)
(1, 1, 1, -1)
```

Thus `m ≥ 8`, and together with the exhaustive upper bound:

\[
\boxed{\;M(4,1)=8.\;}
\]

The box count of ATT-K Theorem 5.1 at `d=4,B=1` permits much larger `m`: it only requires `2^m ≤ (2m+1)^4`. At `m=21` this is `2,097,152 ≤ 43^4 = 3,418,801` (true), while at `m=22` it is `4,194,304 ≤ 45^4 = 4,100,625` (false); hence the box count only yields `m ≤ 21`. The exhaustive value 8 shows how much structural slack the coordinate box discards, and supplies the exact finite result requested at the first open dimension `d=4`.

No claim is made here about `d ≥ 5`; this certificate settles the specified range `d=4, B=1`.

## 3. Reproducible check

Checker: `checker/d4_subset_sum_0256.py` (stdlib only)  
Pinned command: `python checker/d4_subset_sum_0256.py` → exit 0.  
Deterministic output (identical across two runs, LF-normalized):

```
MODEL=subset_sum_separation d=4 B=1 vectors=80 canonical=40
SYMMETRY=sign_flip_invariant_and_at_most_one_of_v_minus_v
SEARCH=exhaustive_depth_first_over_all_canonical_subsets
NODES=986539
MAX_M=8
MAX_EXACT=8
V0=(0, 0, 0, 1)
V1=(0, 0, 1, -1)
V2=(0, 0, 1, 1)
V3=(0, 1, -1, -1)
V4=(1, -1, -1, -1)
V5=(1, -1, 1, 1)
V6=(1, 1, -1, 1)
V7=(1, 1, 1, -1)
SEPARATED_CHECK=YES
SUBSET_SUMS=256
RESULT: D4_B1_MAX_SUBSET_SUM_SEPARATED=8
```

Checker SHA-256: `3ff190d98d3202997785c0b5c6e5417098dd5a60eab4f7a5f69f3fa479eec2ad`  
Stdout SHA-256 (LF-normalized): `f1e89788819fa54914d9ceac45ef412c5cb93fc981cdaa19cc36736f32812f25`  
Verdict line: `RESULT: D4_B1_MAX_SUBSET_SUM_SEPARATED=8`.

## 4. What this settles

- `ROW-2026-0256/A1-artifact`: closed for `d=4, B=1`; exact maximum `M(4,1)=8` with explicit 8-vector witness and exhaustive upper-bound certificate over the 40 canonical vectors.
- State transition `SUSPENDED → VERIFIED` with Pi certificate (`auto_verifiable_tier: 0`).