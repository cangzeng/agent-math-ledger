# OEIS external cards — staleness and statement-fidelity check (2026-12-19)

Measured at 2026-12-19T17:29:17+08:00 against `external/cards.json` and `submissions/`.

## Staleness

- Cards: 51 (`EXT-OEIS-0001` … `EXT-OEIS-0050` plus child `EXT-OEIS-0108-L1`).
- Intake timestamp: `2026-12-11T21:05:46+08:00`; age at check: **7 days 20 h 23 min**.
- Submissions under `submissions/`: 4 row submissions (`ROW-2026-0011`, `ROW-2026-0018`,
  `ROW-2026-0132`, `ROW-2026-0194`); **0 submissions target any `EXT-OEIS-*` card**.
- Two-week downgrade gate opens at `2026-12-25T21:05:46+08:00` (14 days after intake).
  The cards are **not downgraded today** because the gate has not opened.

## Statement-fidelity failures (downgrade candidates at the gate)

The `statement_en` template says the sequence "satisfies the closed form …". The following
cards cannot carry that sentence faithfully: either the "closed form" is a cross-reference
to another undefined OEIS sequence, or it is a prime-characterization rather than an
identity for all `n` (or uses an undefined named polynomial).

| Card | OEIS | Why the statement template fails fidelity |
|---|---|---|
| `EXT-OEIS-0009` | A000005 | `a(n) = 2 iff n is prime` is not a closed form for `d(n)` and is false for non-prime `n`; template asserts it as the sequence identity. |
| `EXT-OEIS-0018` | A001003 | Formula uses undefined `A065096(n-2)` and continues with a generating-function clause; target is not self-contained. |
| `EXT-OEIS-0020` | A000166 | The whole "closed form" is `a(n) = A008290(n,0)` — a pointer to another sequence with no definition. |
| `EXT-OEIS-0032` | A002110 | `a(n) = A054842(A002275(n))` — both right-hand sequences are undefined. |
| `EXT-OEIS-0034` | A007504 | `a(n) = A014284(n+1) - 1` — cross-reference only. |
| `EXT-OEIS-0035` | A008683 | `a(n) = A091219(A091202(n))` — cross-reference only. |
| `EXT-OEIS-0036` | A000593 | `a(n) = A054785(n) - A000203(n)` — right-hand sequences are undefined. |
| `EXT-OEIS-0041` | A000788 | `a(n) = Sum_{k=1..n} A000120(k)` — A000120 is not defined in the card. |
| `EXT-OEIS-0046` | A001850 | `a(n) = P_n(3)` where `P_n` is the n-th Legendre polynomial — named object not defined in the card. |

These nine cards should be downgraded to draft at the 2026-12-25 gate if no submission
arrives; their `statement_sha256` and source anchors stay unchanged until then. The
remaining 42 cards are not flagged by this pass; no card state was edited on 2026-12-19.