# ALL-TASK RECOGNITION

**Non-exchangeable work recognition — never folded into the settled leaderboard.**

Settled credit remains `data/leaderboard.json` (`leaderboard/v1`): **total_score 856.0** = closure 290.0 + T2 draft 312.0 + work 254.0. This page adds no points, no rank, and no tier change; it exists so completed merged work in every task family is visible rather than silently disappearing off the scoreboard.

`as_of=2026-12-27T16:22:25+08:00` · derived by `tools/build_recognition_board.py` · machine-readable: `data/recognition-board.json` · [recognition.html](recognition.html)

## Summary

- Settled score remains **856.0** (unchanged).
- Run-proof receipts recognized: **29** total — **28** exit-0, **1** failed record, **2** already settled via reproduction work credit, **26** exit-0 recognized here only.
- Submission directories with origin: **17**; not yet on settled board: **5** (all recognition-only).

## Task-family coverage

| task family | completed / evidence | on settled board? | settled lane | note |
|---|---:|---|---|---|
| Closed ledger rows (closure lane) | 39 | yes | closure credit (total_closure_credit=290.0) | Sum of rows_closed on data/leaderboard.json rows (math closure rows, including the 4 EXT-FC S2 CLOSED cards); physics/falsification cross-ledger closure credit is carried separately in total_closure_credit. |
| Lean S1-only ARTIFACT_STATED cards | 3 | yes | work credit: s1_artifact 2.0 each | Merged S1-only cards; never closure credit. The 96 EXT-FC S1-UPSTREAM cards are upstream-supplied inputs, not agent completions. |
| Lean S2 CLOSED cards (EXT-FC) | 4 | yes | closure credit: 10.0 each (EXT-FC S2) | Only verified_by=lean closures enter this count. |
| T2 draft deliverables (data / formalization / split) | 23 | yes | T2 draft credit (total=312.0) | 21 T2 action cards are fulfilled; 23 ledger entries cover 22 distinct action ids (the supplementary split action has two authored entries). |
| Work-credit records (method receipt / reproduction / external artifact) | 65 | yes | work credit (total=254.0; external_artifact=2, method_receipt=41, reproduction=19, s1_artifact=3) | Includes 3 S1-only cards; 2 of the 19 reproduction entries are math run-proof receipts (ROW-2026-0194, ROW-2026-0402). |
| Merged run-proof receipts (R-runnable / A-provenance / C-run-once / legacy) | 29 | recognition-only | none as a board lane; 2 receipts already appear inside reproduction work credit | 29 receipts total: 28 exit-0, 1 exit-1 failed record, 2 settled via reproduction, 26 exit-0 receipts recognized here only. |
| Work-order family: R-runnable | 16 | recognition-only | one receipt settled as reproduction work credit; rest recognition-only | 41 orders; 16 run-proof receipts (7 also carry an A-provenance order; one settled via reproduction, 15 recognition-only exit-0); no separate R-runnable credit lane. |
| Work-order family: A-provenance | 7 | recognition-only | none; recognition-only | 7 orders; 7 exit-0 run-proof receipts (all 7 also carry an R-runnable order), none registered in any credit lane. |
| Work-order family: B-artifact | 0 | yes | external_artifact work credit lane exists (2 merged entries) | 141 orders; no B-artifact order is closed yet (138 ARTIFACT_OPEN, 3 JUDGEMENT cards in tasks.json). |
| Work-order family: E-external-S1 | 0 | recognition-only | s1_artifact work credit on merge (2.0 each) | 51 orders open; worked example at docs/examples/lean-s1-EXT-OEIS-0050/ (not merged, no credit). |
| Work-order family: C-ratify-queue | 0 | recognition-only | none | 1 registrar queue order; no completion artifact. |
| Work-order family: F-standing | 0 | recognition-only | none | 1 frozen standing order; no completion artifact. |

## Actor recognition (alphabetical — not a ranking)

| actor | settled total | closure rows | T2 drafts | work entries | recognition-only receipts | recognition-only submissions |
|---|---:|---:|---:|---:|---:|---:|
| `david8881818` | 366.0 | 37 | 2 | 18 | 1 | 3 |
| `hong9great` | 230.0 | 0 | 9 | 17 | 0 | 0 |
| `oliver6661818` | 94.0 | 1 | 2 | 21 | 0 | 0 |
| `tinitbig` | 124.0 | 0 | 9 | 1 | 0 | 0 |
| `weijiewu8` | 16.0 | 0 | 0 | 4 | 0 | 0 |
| `zambodotdev` | 4.0 | 1 | 0 | 0 | 0 | 0 |
| `ziqingsuper` | 22.0 | 0 | 1 | 4 | 0 | 0 |

## Run-proof receipts (all merged records)

| task_id | work-order kind | exit | settled lane | attributed actor | recognition status |
|---|---|---:|---|---|---|
| `ROW-2026-0009/T2-dual` | C-run-once | 1 | none | unrecorded | failed_run_record |
| `ROW-2026-0011/ALIGN-0005` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0012/T3-hunt-P12` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0013/T3-hunt-P13` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0014/META-L0` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0016/ALIGN-0001` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0017/T3-hunt-P17` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0018/T2-manifest` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0024/DERIVED-01` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0091/DERIVED-01` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0128/DERIVED-01` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0130/Pi-list-total5` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0130/Pi-witness-total4` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0131/Pi-witness-partial9` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0132/Pi-witness-jacobian` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0134/DERIVED-01` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0148/DERIVED-01` | A-provenance / R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0193/T1-recompute` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0194/T1-enumerate` | legacy_or_unmatched | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0195/T1-enumerate` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0209/C1-enumerate-2x2-box2` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0243/T1-enumerate` | legacy_or_unmatched | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0336/T1-recompute` | R-runnable | 0 | none | `david8881818` | recognized_uncredited |
| `ROW-2026-0347/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0398/cap-set-f3-8` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0402/T1-recompute` | R-runnable | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0444/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0454/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0469/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |

## Submission directories with evidence not yet on settled board

| directory | task_id | origin actor | status |
|---|---|---|---|
| `submissions/ROW-2026-0018` | `ROW-2026-0018/T2-manifest` | unrecorded | recognized_uncredited |
| `submissions/ROW-2026-0132` | `ROW-2026-0132/Pi-witness-jacobian` | unrecorded | recognized_uncredited |
| `submissions/ROW-2026-0245` | `ROW-2026-0245/A1-artifact` | `david8881818` | recognized_uncredited |
| `submissions/ROW-2026-0336` | `ROW-2026-0336/T1-recompute` | `david8881818` | recognized_uncredited |
| `submissions/ROW-2026-0347` | `ROW-2026-0347/A1-artifact` | `david8881818` | recognized_uncredited |

## Boundary

- Settled leaderboard has three buckets only: closure credit + T2 draft credit + work credit.
- Recognized-uncredited receipts are visible here but are not points, not rank, and not exchangeable.
- Actor attribution is never guessed: it comes from the settled ledger, origin.json submitter/agent, or stays null.
- A run-proof receipt is not a closure; a failed receipt stays recorded as a failed run.

Settlement still requires a registrar-registered entry in `data/leaderboard.json` inputs: closure checker, `data/t2-credit-ledger.json`, or `data/global-credit-ledger.json` with a merged artifact and recorded actor. This page does not award, convert, or backfill credit.
