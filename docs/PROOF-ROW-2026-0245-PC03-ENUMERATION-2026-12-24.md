# ROW-2026-0245 / PC-03 — bounded exact enumeration of minimal coalitions (n ≤ 7)

Status: **bounded artifact receipt, `closure_allowed=false`.** This document does **not** prove
Conjecture 6.1 for all `n`, and it does **not** exhibit a counterexample. It records an exhaustive,
reproducible computation over the whole declared domain for `n = 4..7`, which is exactly the range
the corpus designates as the first test window ("a first counterexample is expected between n = 7
and 18"), narrowed to its first value.

Issuer: `david8881818` (key `david8881818-2026-12-23`, raw-pubkey SHA-256
`722dc095e15f1e69687d52f15967ea420174e47a1f7e73e5f0063686da64ff9b`), 2026-12-24.

## 1. Object and convention

The row's `text` and `definition_refs` define `M(n)` as the maximum number of minimal coalitions
over `n`-vertex control networks, and state `M(n) = 1 + g(n-2)` with `g` the extremal
integer-partition product.

Reading used here (and checked against the corpus table):

- a **coalition** is a minimal `s`-`t` separator of the network, i.e. a minimal transversal of the
  `s`-`t` paths; the empty set is not counted, so a network with no `s`-`t` path contributes `0`;
- the counted quantity is `mu(N) = 1 + #{non-empty minimal s-t separators}` — the leading `1` is the
  trivial coalition carried by the corpus' `1 + g(n-2)`.

This reading is forced by the data: counting minimal vertex cuts without the `+1` gives maxima
`2, 3, 4` at `n = 4, 5, 6`, i.e. exactly one less than the corpus table `3, 4, 5`; with the `+1`
the table is reproduced term by term. The convention is therefore not a free choice, it is the one
the corpus uses.

## 2. Declared domain (finite, exhaustive, no sampling)

Vertices `{0, 1, ..., n-1}`, source `s = 0`, sink `t = n-1`; every ordered pair `i < j` may carry
the edge `i -> j` independently. There are `C(n,2)` positions, hence exactly `2^C(n,2)` labelled
acyclic networks, all of them visited.

Why this is the whole class: any acyclic control network with a designated source and sink admits a
topological order with the source first and the sink last; relabelling by that order yields a member
of the enumerated family, and the number of minimal `s`-`t` separators is invariant under relabelling.
So the maximum over this family is `M(n)` for every `n` enumerated.

## 3. Result

| n | networks | `s`-`t` connected | max minimal cuts | `mu = 1 + max` | `1 + g(n-2)` | match | maximisers |
|---|---|---|---|---|---|---|---|
| 4 | 64 | 47 | 2 | 3 | 3 | yes | 1 |
| 5 | 1,024 | 841 | 3 | 4 | 4 | yes | 1 |
| 6 | 32,768 | 28,999 | 4 | 5 | 5 | yes | 17 |
| 7 | 2,097,152 | 1,947,545 | 6 | 7 | 7 | yes | 80 |

`g(2..5) = 2, 3, 4, 6`.

Consequences, stated at their exact strength:

- the corpus table for `n ≤ 6` is reproduced exactly (`3, 4, 5`);
- at `n = 7` the paper's explicit construction value `7 = 1 + g(5)` is confirmed to be **maximal**,
  not merely attained: all 2,097,152 networks were enumerated and none reaches 8;
- therefore **any counterexample to Conjecture 6.1 has `n ≥ 8`**. The search window shrinks from
  `[7, 18]` to `[8, 18]`.

Witness at `n = 7` (one of the 80 maximisers, the `K_{2,3}`-shaped network):

```
0->1 0->3 1->2 2->6 3->4 4->5 5->6
minimal separators (6): {1,3} {2,3} {1,4} {2,4} {1,5} {2,5}
```

i.e. `parallel_2` in series with `parallel_3`, `2 * 3 = 6` cuts, `mu = 7`.

Cut-count histogram at `n = 7` (connected networks only):
`0: 1048576, 1: 639184, 2: 230352, 3: 24016, 4: 5208, 5: 129, 6: 80`.
(The `0` bucket is the full complement of non-connected networks, `2^21 - 1947545`.)

## 4. Independence of the computation

Two routes are run in the same pinned command and compared:

1. **numpy bitset route.** `family[S]` is a bitmask over networks: bit `S` set iff the internal
   vertex set `S` carries an `s`-`t` path. `C` is a separator iff no path avoids `C`; `C` is minimal
   iff additionally no `C - {i}` is a separator.
2. **stdlib route.** `_pure_mincuts` builds adjacency lists, runs BFS on `G - C` as explicit Python
   sets, and tests minimality per element. `_pure_enumerate` re-enumerates `n ≤ 6` from scratch.

Agreement observed: `n = 4, 5, 6` full pure re-enumeration agrees in both maximum and maximiser
count; all 80 maximisers at `n = 7` are rechecked by the stdlib route (0 mismatches); a random
cross-sample of 3,000 networks out of 2,097,152 at `n = 7` (seed `20261224`) gives 0 mismatches.

A defect found and fixed during this work is recorded rather than hidden: the first version of the
bitset route counted separators for networks with no `s`-`t` path (a network's "empty separator" is
not a coalition), which produced 198 mismatches in the 3,000-network cross-sample; the fix
(`cnt[family == 0] = 0`) makes the two routes agree everywhere. The published receipt is from the
fixed script, and the receipt's `checker_sha256` pins the fixed bytes.

## 5. What is not claimed

- No proof of `M(n) = 1 + g(n-2)` for general `n`; the `3^{1/3}` growth base of Note 6.1 is untouched.
- No counterexample; the row therefore stays `SUSPENDED` and the A1-artifact slot stays `open`.
- `n = 8` is `2^28 = 268,435,456` networks with `2^6 = 64` separator masks — about 128x the work of
  `n = 7` in networks alone. It is a legitimate next receipt at a larger budget, not part of this one.

## 6. Reproduction

```
python checker/enumerate_coalitions_0245.py --nmax 7 --verify-pure
```

- exit code `0`
- `stdout_sha256 = 564c7bbe8342e297c1f534770714c450101bfae581dec752d4ce03547747d598` (1,865 bytes, LF)
- `checker_sha256 = c34cc6383e07b57aa6819022ff014da093d7f8c839b52cb6591a07b32d8914c0` (10,149 bytes, LF)
- verdict line: `RESULT: PC03_EXACT_ENUMERATION_M_N_EQUALS_1_PLUS_G`
- stdout is byte-identical across repeated runs (the wall-clock line goes to stderr on purpose, so
  the receipt stays reproducible)
- receipt files: `submissions/ROW-2026-0245/A1-artifact/{origin.json,receipt.json,acceptance_check_output.txt}`