# ROW-2026-0347 / A1-artifact — the crown family and the equality d(P) = w(P)

**Task (QGB-13).** Characterise `d(P) = w(P)` structurally, or give an explicit infinite
family that separates equality from strict excess.

This submission takes the second route, and records the finite evidence that fixes what a
characterisation would have to say on small posets.

Conventions are those of `checker/twoboundary_census_n6.py`:

```
d(P) = n - rank_{F2}(Z_P),   Z_P = strict-order matrix (rows = upper sets)
w(P) = width (largest antichain)
```

## 1. Proposition (infinite family)

For `k >= 2` let `S_k` be the crown on `2k` elements: lower elements `a_0..a_{k-1}`,
upper elements `b_0..b_{k-1}`, with the only comparabilities

```
a_i < b_i,   a_i < b_{i+1}      (indices mod k).
```

Then

```
w(S_k) = k,    rank_{F2}(Z_{S_k}) = k - 1,    d(S_k) = k + 1,
```

hence `d(S_k) - w(S_k) = 1` for every `k >= 2`. `S_2` is the diamond `2+2`, `S_3` is the
six-element 3-crown.

`submissions/ROW-2026-0347/A1-artifact/crown_family.py` verifies this for `k = 2..30` by direct rank computation over F2
and by an exact width computation (Dilworth: `w = n - maximum matching`). The argument for
general `k` is in `METHOD.md`.

**Consequence.** `d = w` is not a theorem about posets. Any structural characterisation has
to exclude the whole infinite family `{S_k}` — a single forbidden-subposet list cannot be
finite unless it already contains every `S_k` up to some bound that the list itself explains.

## 2. Bounded census (all labelled posets, exhaustive)

| domain | labelled posets | `d > w` | `d > w` with no induced `2+2` |
|---|---|---|---|
| `n <= 5` | 4473 | 266 | 0 |
| `n = 6` | 130023 | 11690 | 120 |

* The `266 / 4473` reproduces the count recorded in Volume K, which is the check that the
  convention `d = n - rank_{F2}(Z_P)` is the one the volume uses.
* The 120 posets of order 6 that have `d > w` and no induced `2+2` are **exactly** the
  labelled copies of `S_3`: `120 = 6!/|Aut(S_3)| = 720/6`. None of them is a new shape.
* Every `d > w` poset of order `<= 5` contains an induced `2+2`. So on `n <= 6` the minimal
  witnesses of strict excess are `S_2` and `S_3`, and `S_3` is the first one that `2+2`-free
  posets cannot see.

## 3. What is not proved, stated plainly

* The Proposition is proved for all `k` in `METHOD.md`, but it is a statement about one
  family, not a characterisation of the equality class `{P : d(P) = w(P)}`.
* `2+2` is necessary but **not** sufficient to destroy equality: at `n = 5`, 240 posets
  contain an induced `2+2` and still satisfy `d = w`. The census above counts this
  explicitly, so any claim of the form "`d = w` iff `2+2`-free" is false.
* Whether `d > w` forces an induced `S_k` for some `k >= 2` is open beyond `n = 6`. The
  census says it holds there; it is not proved in general.

`closure_allowed = false`: this is a structural artifact with an infinite separating family
plus a bounded census. It does not close QGB-13, and it does not claim to.

## 4. Reproduce

```
python3 submissions/ROW-2026-0347/A1-artifact/crown_family.py
```

Stdlib only, deterministic stdout, no network. The last line is

```
RESULT: CROWN_FAMILY_AND_CENSUS_PASS
```

Full unedited stdout is in `acceptance_check_output.txt`; the two independent runs used for
the byte comparison are byte-identical (`stdout_sha256` in `receipt.json`).