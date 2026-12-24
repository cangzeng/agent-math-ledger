# PROOF — ROW-2026-0222 / AS-13 Independent static check of P1

**Timestamp (UTC):** 2026-12-23T01:12:13Z  
**Actor:** david8881818  
**Cell:** ROW-2026-0222 / AS-13 — volume G §8.7 register item eight; §8.6 blocking clause four  
**Certificate class:** Sigma (closed here as a Pi receipt artifact)

## Receipt claim

The AS-13 receipt requires: (i) the static check rerun on a clean clone; (ii) the finite
window stated explicitly; (iii) the O(n²) comparison bound of P1 recomputed; and (iv) the
global chamber conclusion of P2 left explicitly untouched. The closure is a receipt
artifact plus a check script carrying one check per clause; acceptance is every clause
check exiting 0, with two independent routes where applicable agreeing.

## Declared finite window and model

- Window: finite object sets with n objects for every integer n = 1..24 inclusive.
- For each n, phases are assigned exactly as rational numbers φ(i) = (i+1)/n in
  `fractions.Fraction` (no floating point).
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

```text
python checker/static_p1_0222.py
```

Exit code 0; two consecutive runs produce byte-identical LF stdout. The checker hashes
its own committed bytes with CRLF normalized to LF, so the self-reported
`CHECKER_SHA256=` equals the committed blob hash on both Windows and Linux; stdout is
forced to LF on every platform.

- checker sha256: daaf76bc153d2a236a7916142d64fd39e25c1e37b0582358a48a801a15be6231
- stdout sha256: 3e3ba26bc4989ece25683942ce2004964136d7b9383f95f770fa7ad246fb626b
- final line: RESULT: P1_STATIC_O_N2_BOUND_RECOMPUTED

## Anti-leakage statement

The finite-window O(n²) comparison bound is confined to the finite object sets and
explicit subobject relations stated above. It is not used for, and does not support, any
global chamber count or uniqueness conclusion of P2; the P2 indicator remains NOT_RUN.

## Failure branch

If any clause fails, the checker exits 1 and prints
RESULT: P1_STATIC_O_N2_BOUND_FAILED; an over-bound comparison count is explicitly
rejected by the same predicate used in the recomputation.
