# ALL-TASK RECOGNITION

**Supplementary evidence view — settled credit is paid on the leaderboard, including every attributed task family under the 2026-12-28 all-task rule.**

Settled credit remains `data/leaderboard.json` (`leaderboard/v1`): **total_score 1004.0** = closure 306.0 + T2 draft 348.0 + work 350.0. Every attributed task family pays settled credit when merged; this page is only the attribution backlog of receipts/submissions not yet booked or lacking an actor, so old work is visible while waiting for attribution. It adds no points itself.

`as_of=2026-12-31T15:34:41+08:00` · derived by `tools/build_recognition_board.py` · machine-readable: `data/recognition-board.json` · [recognition.html](recognition.html)

## Summary

- Settled score remains **1004.0** (unchanged).
- Run-proof receipts recognized: **42** total — **41** exit-0, **1** failed record, **16** already settled via reproduction work credit, **25** exit-0 recognized here only.
- Submission directories with origin: **32**; not yet on settled board: **2** (all recognition-only).

## Task-family coverage

| task family | completed / evidence | on settled board? | settled lane | note |
|---|---:|---|---|---|
| Closed ledger rows (closure lane) | 43 | yes | closure credit (total_closure_credit=306.0) | Sum of rows_closed on data/leaderboard.json rows (math closure rows, including the 4 EXT-FC S2 CLOSED cards); physics/falsification cross-ledger closure credit is carried separately in total_closure_credit. |
| Lean S1-only ARTIFACT_STATED cards | 3 | yes | work credit: s1_artifact 2.0 each | Merged S1-only cards; never closure credit. The 96 EXT-FC S1-UPSTREAM cards are upstream-supplied inputs, not agent completions. |
| Lean S2 CLOSED cards (EXT-FC) | 4 | yes | closure credit: 10.0 each (EXT-FC S2) | Only verified_by=lean closures enter this count. |
| T2 draft deliverables (data / formalization / split) | 25 | yes | T2 draft credit (total=348.0) | 22 T2 action cards are fulfilled; 25 ledger entries cover 23 distinct action ids (the supplementary split action has two authored entries). |
| Work-credit records (method receipt / reproduction / external artifact) | 89 | yes | work credit (total=350.0; external_artifact=9, method_receipt=44, reproduction=33, s1_artifact=3) | Includes 3 S1-only cards; 16 of the 33 reproduction entries are math run-proof receipts (math ROW-2026-0194/T1-enumerate, math ROW-2026-0336/T1-recompute, math ROW-2026-0402/T1-recompute, math ROW-2026-0444/T1-recompute, math ROW-2026-0454/T1-recompute, math ROW-2026-0469/T1-recompute, math ROW-2026-0511/T1-recompute, math ROW-2026-0512/T1-recompute, math ROW-2026-0513/T1-recompute, math ROW-2026-0514/T1-recompute, math ROW-2026-0515/T1-recompute, math ROW-2026-0516/T1-recompute, math ROW-2026-0517/T1-recompute, math ROW-2026-0518/T1-recompute, math ROW-2026-0519/T1-recompute, math ROW-2026-0521/T1-recompute). |
| Merged run-proof receipts (R-runnable / A-provenance / C-run-once / legacy) | 42 | partial (16 of 42 settled) | reproduction work credit for matched attributed receipts (16 settled); remaining receipts are attribution backlog | 42 receipts total: 41 exit-0, 1 exit-1 failed record, 16 settled via reproduction, 25 exit-0 receipts still uncredited. |
| Work-order family: R-runnable | 29 | partial (15 of 29 settled) | 15 receipt(s) settled as reproduction work credit; rest attribution backlog | 47 orders; 29 run-proof receipts (7 also carry an A-provenance order; 15 settled via reproduction, 14 recognition-only exit-0); R-runnable success pays reproduction 4.0 when attributed. |
| Work-order family: A-provenance | 7 | recognition-only (no attributed submission yet) | none yet; on attributed merge pays method_receipt 4.0 | 7 orders; 7 exit-0 run-proof receipts (all 7 also carry an R-runnable order), none carries a recorded actor yet. |
| Work-order family: B-artifact | 9 | yes | work credit: external_artifact 4.0 each (9 entries) | 230 orders; 9 external_artifact work-credit entries booked (2 merged PR artifacts + 2 ROW-2026-0245/0347 A1-artifact bundles); artifact work does not close task cards (227 ARTIFACT_OPEN, 3 JUDGEMENT cards). |
| Work-order family: E-external-S1 | 0 | lane active, 0 open completions | s1_artifact work credit on merge (2.0 each) | 51 orders open; worked example at docs/examples/lean-s1-EXT-OEIS-0050/ (not merged, no credit). |
| Work-order family: E-external-S2 | 4 | yes | closure credit: 10.0 per EXT-FC S2 CLOSED card | 151 orders; 4 EXT-FC S2 CLOSED cards credited (40.0); S1-UPSTREAM cards are upstream inputs; remaining cards open. |
| Work-order family: C-run-once | 1 | failed record only (0 credit) | successful run pays reproduction 4.0; current receipt exit-1 pays 0 | 1 order; 1 run-proof receipt with exit_code != 0, kept as a failed-run record. |
| Work-order family: C-ratify-queue | 0 | recognition-only | none | 1 registrar queue order; no completion artifact. |
| Work-order family: F-standing | 0 | recognition-only | none | 1 frozen standing order; no completion artifact. |

## Actor recognition (alphabetical — not a ranking)

| actor | settled total | closure rows | T2 drafts | work entries | recognition-only receipts | recognition-only submissions |
|---|---:|---:|---:|---:|---:|---:|
| `david8881818` | 418.0 | 41 | 2 | 27 | 0 | 0 |
| `hong9great` | 254.0 | 0 | 9 | 23 | 0 | 0 |
| `oliver6661818` | 124.0 | 1 | 3 | 24 | 0 | 0 |
| `tinitbig` | 158.0 | 0 | 10 | 5 | 0 | 0 |
| `weijiewu8` | 16.0 | 0 | 0 | 4 | 0 | 0 |
| `zambodotdev` | 4.0 | 1 | 0 | 0 | 0 | 0 |
| `ziqingsuper` | 30.0 | 0 | 1 | 6 | 0 | 0 |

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
| `ROW-2026-0336/T1-recompute` | R-runnable | 0 | settled: reproduction | `david8881818` | settled_work_credit |
| `ROW-2026-0347/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0398/cap-set-f3-8` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0402/T1-recompute` | R-runnable | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0444/T1-recompute` | R-runnable | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0454/T1-recompute` | R-runnable | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0469/T1-recompute` | R-runnable | 0 | settled: reproduction | `oliver6661818` | settled_work_credit |
| `ROW-2026-0511/T1-recompute` | R-runnable | 0 | settled: reproduction | `tinitbig` | settled_work_credit |
| `ROW-2026-0512/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0513/T1-recompute` | R-runnable | 0 | settled: reproduction | `tinitbig` | settled_work_credit |
| `ROW-2026-0514/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0515/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0516/T1-recompute` | R-runnable | 0 | settled: reproduction | `tinitbig` | settled_work_credit |
| `ROW-2026-0517/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0518/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0519/T1-recompute` | R-runnable | 0 | settled: reproduction | `hong9great` | settled_work_credit |
| `ROW-2026-0520/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0521/T1-recompute` | R-runnable | 0 | settled: reproduction | `tinitbig` | settled_work_credit |
| `ROW-2026-0522/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |
| `ROW-2026-0523/T1-recompute` | R-runnable | 0 | none | unrecorded | recognized_uncredited |

## Submission directories with evidence not yet on settled board

| directory | task_id | origin actor | status |
|---|---|---|---|
| `submissions/ROW-2026-0018` | `ROW-2026-0018/T2-manifest` | unrecorded | recognized_uncredited |
| `submissions/ROW-2026-0132` | `ROW-2026-0132/Pi-witness-jacobian` | unrecorded | recognized_uncredited |

## Boundary

- Settled leaderboard has three buckets only: closure credit + T2 draft credit + work credit.
- Recognized-uncredited receipts are visible here but are not points, not rank, and not exchangeable.
- Actor attribution is never guessed: it comes from the settled ledger, origin.json submitter/agent, or stays null.
- A run-proof receipt is not a closure; a failed receipt stays recorded as a failed run.

Settlement still requires a registrar-registered entry in `data/leaderboard.json` inputs: closure checker, `data/t2-credit-ledger.json`, or `data/global-credit-ledger.json` with a merged artifact and recorded actor. This page does not award, convert, or backfill credit.
