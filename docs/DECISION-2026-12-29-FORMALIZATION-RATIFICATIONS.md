# DECISION 2026-12-29 — formalization pins for ROW-2026-0002/D2 and ROW-2026-0204/T1-flow

- Status: ACTIVE (registrar decision, 2026-12-29 Asia/Shanghai).
- Machine record: `data/formalization-pins.json` (`aml-formalization-pins/v1`).
- Scope: PR #129 (`proposals/formalization-ROW-2026-0002-D2-multicase-envbind.json`) and PR #162 (`proposals/formalization-ROW-2026-0204-T1-flow-hong-tinitbig.json`).

## Measured inputs

| item | measured value |
|---|---|
| PR #129 | merged 2026-12-29T09:50:32Z as `30173f6c28876ac6fdf8b81ac91ce8d0f6277565` |
| PR #129 proposal_id / raw-byte sha256 | `formalization-ROW-2026-0002-D2-multicase-envbind` / `444076f99850ed0542f2491b2978823100280a865805c1e8680b12a125faa5b6` |
| PR #162 | merged 2026-12-29T09:52:10Z as `2aa215cb2bae55254b12bcba74a17365287756bd` |
| PR #162 proposal_id / raw-byte sha256 | `formalization-ROW-2026-0204-T1-flow-tinitbig` / `f9f7be9cd52160c3ddbada5bb3e9adb79e932ce4863ffa133e8146ed40d754e1` |
| structural gate on both merged files | `DRAFT_VALID` (F1–F7 PASS; `changes_row_state=false`) |

The competing D2 proposal `proposals/formalization-ROW-2026-0002-D2-repro-consensus-tinitbig.json` (`proposal_sha256` `f93b28f99bfde3ab09b824aee5075ca5f01e6f8b28e0ea7e0ff5e3e90d967325`) remains on record under `competitive_coexistence/v1`.

## Decision

1. **Pin ROW-2026-0002/D2 to the revised #129 candidate.** The 2026-12-26 registrar comment promised to merge the revised draft and add a D2 pin after a clean 48-hour window with no stronger competing revision. The window expired; the revision addresses the three review points (oracle-free isolated runtime, complete `verifier_code` manifest over entrypoint and helpers, per-case expected hashes and lockfile binding), CI `draft-shape` passed, and no competing revision arrived. Recorded pin:
   `pin-0002-d2-2026-12-29`, targeting `ROW-2026-0002/D2`.
   The tinitbig candidate stays an available coexisting draft; it is not deleted and its earlier T2 draft credit is not reversed. This pin applies prospectively to future D2 submissions and does not rewrite any prior receipt.

2. **Pin ROW-2026-0204/T1-flow to the #162 research-definition contract.** The merged proposal fixes "determine the long-term behaviour" to three branches (B1 classification, B2 singularity exhibit, B3 dichotomy) with a frozen class declaration and branch-level acceptance/rejection conditions. Recorded pin:
   `pin-0204-t1-flow-2026-12-29`, targeting `ROW-2026-0204/T1-flow`.
   The pin covers only the research record contract and evidence standard; it does not assert any mathematical theorem and does not turn this slot into a T0/T1 card.

3. **Seats are not rewritten by this decision.** `SEAT-ROW-2026-0002-D2` remains `INVITED` (invitee `zambodotdev`, no claim or memo) and `SEAT-ROW-2026-0204-T1-flow` remains `OPEN` (no claim or memo). A registrar pin is recorded in `data/formalization-pins.json` and does not depend on a seat memo; the seat state machine is left untouched rather than back-filled with a memo that never occurred. This matches the 2026-12-26 review note that a seat is not a pin prerequisite.

4. **T2 draft credit is separate from closure.** The two landed drafts are recorded in `data/t2-credit-ledger.json` at the frozen lane weights (`formalization_compete` 18.0 for oliver6661818 on `T2-ACT-ROW-2026-0002-D2`; `research_definition` 18.0 for tinitbig on `T2-ACT-ROW-2026-0204-T1-flow`) and dated in `data/t2-credit-dates.json`. Draft credit is not closure credit and pays no settlement.

## What this does not change

- Both `ROW-2026-0002` and `ROW-2026-0204` remain `SUSPENDED`; no tier, row state, slot status, task, feed, admissibility audit, or receipt is changed.
- No T0 or T1 card, verdict, checker, or closure is created.
- The seat gate continues to treat the existing seats under their current states; no new seat ledger or registry is introduced.
