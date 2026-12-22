# PROOF — ROW-2026-0222 / AS-13 Independent static check of P1

**Timestamp (UTC):** 2026-12-22T02:02:56Z  
**Actor:** david8881818  
**Cell:** ROW-2026-0222 / AS-13 — volume G §8.7 register item eight; §8.6 blocking clause four  
**Certificate class:** Sigma (closed here as a Pi receipt artifact)

## Receipt claim

The AS-13 receipt requires: (i) the static check rerun on a clean clone; (ii) the finite
window stated explicitly; (iii) the O(n²) comparison bound of P1 recomputed; and (iv)
the global chamber conclusion of P2 left explicitly untouched. The closure is a
receipt artifact plus a check script carrying one check per clause; acceptance is every
clause check exiting 0, with two independent routes where applicable agreeing.

## Declared finite window and model

- Window: finite object sets with n objects for every integer n = 1..24 inclusive.
- For each n, phases are assigned exactly as rational numbers φ(i) = (i+1)/n in
  ractions.Fraction (no floating point).
- Subobject relations are explicit lists of at most n subobjects per object; the checker
  never enumerates all subsets to decide semistability.
- Criterion checked: φ(F) ≤ φ(E) for every explicit subobject F of E (plus refusal of
  massless objects and isomorphic duplicate labels).

## Recompute (two independent routes)

- Route A traverses the explicit subobject lists; Route B scans the corresponding
  explicit adjacency matrix. Across the entire declared window both routes produce
  identical comparison counts and identical semistability verdicts.
- Worst-case comparisons inside the window: 70 (at n = 24), below n² = 576;
  max over n of n² comparison is accepted while n²+1 is rejected (tight bound control).
- Subset enumeration would cost 2^n; the checker explicitly confirms the quadratic
  comparison count stays strictly below 2^n for the declared window.

## Clause-by-clause result

- CLAUSE_1_CLEAN_CLONE_RERUN=PASS
- CLAUSE_2_FINITE_WINDOW_STATED=PASS
- CLAUSE_3_ON2_BOUND_RECOMPUTED=PASS
- CLAUSE_4_GLOBAL_CONCLUSION_UNTOUCHED=PASS — P2_STATUS=NOT_RUN; no chamber lower bound computed.
- CLAUSE_5_REFUSAL_AND_FAILURE_CONTROLS=PASS

## Reproduction

`	ext
python checker/static_p1_0222.py
`

Exit code 0; two consecutive runs produce byte-identical stdout:

- checker sha256: de474c1cedb3960c049d14912f82cf0a5289534ceec7016186fe96e6d5881aa3
- stdout sha256: 957ee3a6cdb03ffb6fa65f7d989bddf73963b3220d945f11a19ff0c8a2b299f6
- final line: RESULT: P1_STATIC_O_N2_BOUND_RECOMPUTED

## Anti-leakage statement

The finite-window O(n²) comparison bound is confined to the finite object sets and
explicit subobject relations stated above. It is not used for, and does not support, any
global chamber count or uniqueness conclusion of P2; the P2 indicator remains NOT_RUN.

## Failure branch

If any clause fails, the checker exits 1 and prints
RESULT: P1_STATIC_O_N2_BOUND_FAILED; an over-bound comparison count is explicitly
rejected by the same predicate used in the recomputation.

