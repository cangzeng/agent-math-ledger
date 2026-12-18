# Proof: M+ with interval-intersection queries is still Theta(log N)

**Row:** ROW-2026-0251 (NP3-03, ATT-A2 Appendix F, problem F3)
**Source:** `NP-Complexity-Reduction-corpus/attachments/text/ATT-A2.md@2ef35540af608293420a36a9fbad09d1de8bc090`
**Issuer:** david8881818
**Date:** 2026-12-18

## 1. Model (no-specified-side interval intersection)

Let `N >= 1` and let the unknown object be an interval `[L,R]` with
`1 <= L <= R <= N` (the interval promise of interface M+). An
**interval-intersection query** chooses `1 <= i <= j <= N` and receives

```
Q(i,j) = 1  iff  [L,R] intersects [i,j]
        = 1  iff  (L <= j and R >= i).
```

This query neither names nor assumes a queried side. The original two query
types are its boundary cases:

- prefix direction, `j = N`: `Q(i,N) = 1` iff `R >= i`;
- suffix direction, `i = 1`: `Q(1,j) = 1` iff `L <= j`.

Under the naming in ATT-A2 Theorem 4.3, the paper's `Q<= (i)`
("is there a target position <= i") is `L <= i`, which is exactly `Q(1,i)`
above; the paper's `Q>= (i)` ("is there a target position >= i") is
`R >= i`, which is exactly `Q(i,N)` above. Thus the unrestricted
interval-intersection model contains both prefix and suffix queries as
special cases, without assuming either side.

The task is to identify the whole interval `[L,R]`, not merely one point in it.
Let `D(N)` be the minimum worst-case number of interval-intersection queries
of a deterministic adaptive decision tree that outputs `[L,R]` correctly on
every one of the `M(N) = N(N+1)/2` intervals.

## 2. Matching upper and lower bounds

### Theorem (Theta(log N))

For every `N >= 1`,

```
ceil(log2(N(N+1)/2))  <=  D(N)  <=  2 ceil(log2 N).
```

In particular `D(N) = Theta(log N)`, and more precisely

```
D(N) = 2 log2 N + O(1).
```

### Proof: lower bound (counting)

There are `M(N) = N(N+1)/2` possible inputs `[L,R]`. A deterministic
decision tree of worst-case depth `d` has at most `2^d` leaves. Each input
determines one root-to-leaf answer transcript (the queries are deterministic
functions of earlier answers), and a leaf can output only one interval; hence
no leaf can serve two distinct inputs. Therefore `2^D(N) >= M(N)`, i.e.

```
D(N) >= ceil(log2(N(N+1)/2)).
```

### Proof: upper bound (two monotone bisections)

1. For `1 <= j <= N`, `Q(1,j) = 1` iff `L <= j`. This predicate is monotone
   false then true as `j` increases. Binary search for the least `j` with
   answer 1 determines `L` in at most `ceil(log2 N)` queries.
2. For `1 <= i <= N`, `Q(i,N) = 1` iff `R >= i`. This predicate is monotone
   true then false as `i` increases. Binary search for the greatest `i` with
   answer 1 determines `R` in at most `ceil(log2 N)` queries.

The two searches use `2 ceil(log2 N)` queries in total. Therefore

```
D(N) <= 2 ceil(log2 N).
```

Both search directions are valid unrestricted interval-intersection queries
(`[1,j]` and `[i,N]`), and both only use the interval promise `1 <= L <= R <= N`.
Combining the two bounds gives the theorem. Since
`ceil(log2(N(N+1)/2)) = 2 log2 N - 1 + O(1/N)` and
`2 ceil(log2 N) = 2 log2 N + O(1)`, the leading coefficient is pinned to 2:
the open question F3 cannot change either the exponent (`Theta(log N)`) or
the leading multiplicative constant (it is 2), although it can change an
additive constant.

## 3. Exact small-N minimax check (strict finite advantage)

The checker `checker/interval_intersection_mplus_0251.py` exhaustively
computes the true minimax depth over all deterministic trees with all
`N(N+1)/2` interval-intersection queries, by subset dynamic programming on
the candidate intervals. It also computes the same minimax value when only
the boundary (prefix/suffix) queries `i=1` or `j=N` are permitted.

| N | intervals M | counting lower | D(N) interval | D_prefix_suffix only |
|---:|---:|---:|---:|---:|
| 1 | 1 | 0 | 0 | 0 |
| 2 | 3 | 2 | 2 | 2 |
| 3 | 6 | 3 | 3 | 3 |
| 4 | 10 | 4 | 4 | 4 |
| 5 | 15 | 4 | 4 | 5 |
| 6 | 21 | 5 | 5 | 5 |
| 7 | 28 | 5 | 5 | 6 |
| 8 | 36 | 6 | 6 | 6 |
| 9 | 45 | 6 | 6 | - |
| 10 | 55 | 6 | 6 | - |

For `1 <= N <= 10`, the unrestricted interval model meets the counting lower
bound exactly. At `N=5` its exact worst-case depth is 4 versus 5 for
prefix/suffix-only queries, and at `N=7` it is 5 versus 6. So the
no-specified-side query type is genuinely stronger at finite size, even
though its asymptotic order (indeed its leading constant of 2) is unchanged.
The table is an exact small-N computation, not a claim that equality with the
counting lower bound holds for every N.

## 4. Reproduce

Pinned command (repository root):

```
python checker/interval_intersection_mplus_0251.py
```

Pinned environment: Python 3.8+, standard library only, no network.

Exit code 0; verdict line:

```
RESULT: MPLUS_INTERVAL_INTERSECTION_THETA_LOG_N
```

- script sha256: `b4d750baa124010ecd0e202117a14464839a27a7d25dce0abcfe9730248c5ff9`
- stdout sha256: `f54795c6ea89d84d572c4a4cac86fc0e1f6364539d9bef89c18c7bf9a08af826`
