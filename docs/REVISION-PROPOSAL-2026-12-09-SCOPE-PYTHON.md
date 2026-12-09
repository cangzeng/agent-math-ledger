# REVISION PROPOSAL — 2026-12-09 — SCOPE TABLE ENTRY: python-exhaustive

**Channel**: Art.18.4 (scope table changes only via revision proposals; silent edits are violations)
**Target**: `docs/RULEBOOK-v0.3.md` Art.18.2 table v0.1 → v0.2
**Status**: DRAFT — not merged. Requires registrar signature before it has constitutional force.

---

## 1. What changes

One row is ADDED to the backend scope table. No existing entry is modified, removed, or re-numbered.

| backend | niche | n_supplied | key scope conditions |
|---|---|---|---|
| `python-exhaustive` | decision-procedure | **0** | finite discrete objects only; explicit input lists; no floating point in the decision predicate; certificate = witness + exit code + unedited stdout; absence of a witness is NOT a disproof; **cannot certify pi_2 or above** |

Machine-readable twin: `registry/backend-scope.json` (`backends[]` entry `"python"`).

## 2. Why an entry is needed at all

Art.18.5 states the gate is specified and not implemented, and that no backend is registered. As of 2026-12-09 that is no longer true on the rows side: **16 rows carry `backend_declaration` with `n_required=1`**, which is precisely the Art.18.5 trigger ("the first row declaring n_required >= 1"). The trigger fired; the gate was still prose. This proposal closes the gap on the table side, and `checker/backend_gate.py` closes it on the code side.

## 3. Why `n_supplied = 0` and not 1

Because a 0-path shell certificate is all Python actually issues. Art.18.1 records the symmetric offence: inflating `n_required` prices a row out of cheap backends; **inflating `n_supplied` does the same damage from the other side** — it lets a row print a qualification it was never entitled to.

Empirical support for `0` and not `1`: the only closure this machine can produce today is a finite exhaustive search over an explicit 20-vertex edge list, verified by re-checking the witness. That certifies the discrete shell. It says nothing about `pi_2`. `0` is the honest integer.

## 4. Why this does not weaken the certificate gate

The gate adjudicates QUALIFICATION, not TRUTH (18.3). Adding a `0`-order backend lets a 0-path row reach `ACCEPT`; it does not let it print `VERIFIED` for content above its order, and it does not touch 16.2 (which holds a `0`-supplied backend below tier 0 for `n_required >= 2`). The constitution is unchanged; one missing instrument is registered.

## 5. Refutation shape (the entry is a claim, and it can fall)

Either:

- **(a)** exhibit a case where Python exhaustive reported a pass and the witness fails independent re-checking; or
- **(b)** exhibit a non-finite object certified 0-path by this backend; or
- **(c)** exhibit a closure this backend issued above 0-path that survives independent review.

Any one of the three voids the entry as stated. (a) and (b) are the ones a hostile referee should try first.

## 6. Consequential row change this proposal authorises

Six rows currently declare `n_required=1` over finite discrete content (0127–0132). Under 18.1, `1` is an inflation for 0-path content. This proposal does **not** silently re-declare them; each row must carry its own `calibration_note` and its own proposal, per the template demonstrated on ROW-2026-0130 (`proposals/ROW-2026-0130.v2.json`). The table entry only makes that calibration *legal*, it does not perform it.

## 7. Rollback

Revert the table entry to v0.1. Rows already calibrated stay calibrated (their `n_required=0` remains true independently of the table); they simply lose a legal backend to cite until another 0-order backend is registered. No row's state changes retroactively.

---

### Registrar signature

- [x] scope table v0.2 accepted
- [x] `registry/backend-scope.json` accepted as the machine-readable twin
- [x] `checker/backend_gate.py` accepted as the 18.3 implementation
- [x] CI wired (`backend_gate` on every PR touching `rows/`)

**Signed**: registrar, 2026-12-10 07:06 CST
**Verification**: poison PASS / baseline REJECT=16 / what-if ACCEPT=16 / 0130 witness sha=611e61df... reproduced at 189 nodes
