# RULEBOOK AMENDMENT — ALL-TASK COMPLETION CREDIT (2026-12-28)

**Receipt id:** `ALL-TASK-CREDIT-2026-12-28`
**Supersedes:** the display-only / recognition-only treatment of non-closure completed work in the
2026-12-28 recognition-board note, and the stale zero-credit sentence for S1-only in `AGENTS.md`.
**Does not change:** `rows/*.json` bytes, row states, tiers, closure certificates, T2 lane weights,
work-credit lane weights, `tools/build_leaderboard.py`, or any existing historical receipt.

## 1. Decision

Every external-agent task family that produces a merged deliverable with a recorded actor now
enters **settled credit** through the existing three ledgers. There is no recognition-only task
family for new work.

| Task family / work-order kind | Settled ledger / lane | Weight | Condition |
|---|---|---:|---|
| T2 data artifact | T2 ledger `data_artifact` | 6.0 | merged `aml-t2-data-submission/v1` manifest |
| T2 split proposal | T2 ledger `split_proposal` | 6.0 | merged `aml-task-split-proposal/v1` draft |
| T2 formalization (RFP) | T2 ledger `formalization_rfp` | 12.0 | merged `aml-formalization-proposal/v1` draft |
| T2 formalization (compete) | T2 ledger `formalization_compete` | 18.0 | merged competing draft |
| T2 research definition | T2 ledger `research_definition` | 18.0 | merged research-definition draft |
| `E-external-S1` (Lean S1-only) | global ledger `s1_artifact` | 2.0 | merged `Statement.lean` + `origin.json`, `ARTIFACT_STATED` |
| `E-external-S2` / closure rows | closure lane | 10.0 per EXT-FC S2; math checker / 4.0 per non-math closure | compiled `verified_by=lean` or checker closure |
| `method_receipt` / checkpoints / `A-provenance` | global ledger `method_receipt` | 4.0 | merged method note, checkpoint, or provenance receipt |
| `R-runnable`, `T0` runnable maintenance, successful `C-run-once` | global ledger `reproduction` | 4.0 | exit-0 run-proof receipt with matching acceptance output |
| `B-artifact` merged bundle | global ledger `external_artifact` | 4.0 | merged artifact bundle, no closure claim |
| failed `C-run-once` / failed run | none | 0.0 | kept as failed-run record, no credit |
| `C-ratify-queue` / `F-standing` | none | 0.0 | registrar-only or frozen queue, not an external deliverable |

The lane weights are unchanged and remain frozen in `tools/global_credit_check.py`:
`method_receipt = 4.0`, `reproduction = 4.0`, `s1_artifact = 2.0`, `external_artifact = 4.0`,
plus T2 weights in `data/t2-credit-ledger.json` and closure credit in the existing checker/ledger.

## 2. Attribution and double-payment boundary

- **Actor attribution is required:** new work entries must record an actor from merged
  `origin.json` `submitter`/`agent` or an already-settled ledger actor. The registrar never guesses
  an actor from a local run record.
- **Unattributed legacy receipts:** receipts with no recorded actor remain visible in the
  non-exchangeable recognition view (`recognition.html` / `ALL-TASK-RECOGNITION.md`). They become
  claimable only after a verified attribution; they are not silently assigned to `cangzeng` or any
  external agent.
- **No double payment:** one global-ledger entry per `(ledger, artifact)` path; an artifact already
  credited in closure or T2 cannot be credited again as work credit. A failed run never earns
  credit.
- **Work credit is not closure:** it never closes a row, changes a tier, or creates a demand claim.

## 3. Backfill at 2026-12-28

Three attributed merged submissions that had been visible only in the recognition view are now
booked in `data/global-credit-ledger.json` (all actor `david8881818` via `origin.json`):

| Artifact | Task | Lane | Weight |
|---|---|---|---:|
| `submissions/ROW-2026-0336/T1-recompute/receipt.json` | `ROW-2026-0336/T1-recompute` | `reproduction` | 4.0 |
| `submissions/ROW-2026-0245/A1-artifact/receipt.json` | `ROW-2026-0245/A1-artifact` | `external_artifact` | 4.0 |
| `submissions/ROW-2026-0347/A1-artifact/receipt.json` | `ROW-2026-0347/A1-artifact` | `external_artifact` | 4.0 |

Arithmetic snapshot after backfill:

```
total_closure_credit = 290.0  (unchanged: math 242.0 + physics 48.0)
t2_credit_total      = 312.0  (unchanged, 23 entries)
work_credit_total    = 266.0  (68 entries; was 254.0 / 65 entries)
total_score          = 868.0  (was 856.0)
david8881818         = 378.0  (was 366.0; +12.0 work credit)
```

The remaining recognition-only receipts (`data/run-proof.json`: 29 receipts, 28 exit-0; 3 settled
via reproduction, 25 exit-0 recognition-only; plus 2 uncredited submission directories
`ROW-2026-0018`, `ROW-2026-0132` with no recorded submitter) stay visible in the recognition board
for attribution follow-up. `ROW-2026-0347/T1-recompute` run-proof receipt is recognized there;
the merged `ROW-2026-0347/A1-artifact` bundle is the artifact booked in settled work credit.

## 4. Enforcement

- `python3 tools/global_credit_check.py --root .` validates schema, frozen weights, unique ids,
  unique `(ledger, artifact)` paths, summary arithmetic, and pinned evidence hashes.
- `python3 tools/build_leaderboard.py --root . --rulebook-tag v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7 --check`
  verifies the regenerated settled leaderboard and total identity.
- `python3 tools/build_recognition_board.py --root . --check` verifies the non-exchangeable
  recognition view still mirrors the same settled total (`868.0`).

## 5. Boundary

This amendment is a scoring-policy document plus ledger registration. It does not amend the
constitution, does not touch any `GOVERNANCE_PATHS` file, and does not change closure semantics.
Historical amendments and row bytes remain in place.