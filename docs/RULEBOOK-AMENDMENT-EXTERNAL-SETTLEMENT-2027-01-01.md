# RULEBOOK amendment — external settlement 2027-01-01: derived five-board refresh (procedural, no policy change)

Status: **procedural derived-layer refresh, 2027-01-01.** The merged external submissions
`agent-math-ledger#306` (oliver6661818), `agent-math-ledger#307` (david8881818),
`agent-physics-ledger#34` (david8881818), `agent-physics-ledger#35` (david8881818),
`falsification-ledger#30` (david8881818), `falsification-ledger#31` (david8881818), plus the
backfill of already-merged `agent-math-ledger#276` (david8881818), are settled in
`data/global-credit-ledger.json` (work entries 71 -> 76, work credit 278.0 -> 298.0;
closure entries 14 -> 16, closure credit 56.0 -> 64.0). `tools/build_leaderboard.py`,
`tools/build_recognition_board.py --write`, `tools/build_proof_award_ledger.py --write`,
and `tools/five_board_recognition.py --root . --write` refreshed the derived views because
they embed the rebuilt ledger and leaderboard bytes:

- `data/five-board-recognition.json`: david8881818 proof score 302.00 -> 310.00 (closure raw
  290.0 -> 298.0), chores 88.00 -> 104.00 (22 -> 26 entries); oliver6661818 chores
  86.00 -> 90.00 (23 -> 24 entries); proof total 646.00 -> 654.00; chores total
  278.00 -> 298.00; combined total 392.00 -> 416.00 for david8881818 and
  122.00 -> 126.00 for oliver6661818; leaderboard `total_score` 924.0 -> 952.0,
  `work_credit_total` 278.0 -> 298.0, `total_closure_credit` 298.0 -> 306.0;
  source sha256 entries for `data/global-credit-ledger.json`, `data/leaderboard.json`,
  `data/five-board-recognition.json` inputs updated to the rebuilt bytes. No rule text,
  weight, decay schedule, or ledger amount outside the settled entries changes
  (service 105.50, roster 16.00, thanks 2565.00, founder 10000000.00; pool
  10003610.50 -> 10003638.50).
- `data/proof-award-ledger.json` (derived, non-governance): two cross-ledger closure entries
  `PHY-0063` and `PHY-0064` added (66 -> 68 entries) so raw proof weights reconcile with
  leaderboard `total_closure_credit + t2_credit` actor-by-actor.
- `FIVE-BOARD-RECOGNITION.md`: proof total row, proof per-actor row, chores total row,
  chores per-actor rows, combined rows, and total ledger reconciliation updated to match the
  derived JSON.

No rule text, weight, schedule, constitution path, checker, or `rows/` byte changes.
The affected-rows manifest rehashes all `rows/ROW-*.json` to show that no row file was
modified. The rollback patch reverts the two governance derived files to parent commit
`028cc26cf9929f1019127b4008d6e13c2939200d`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "EXTERNAL-SETTLEMENT-2027-01-01",
  "parent_commit": "028cc26cf9929f1019127b4008d6e13c2939200d",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-EXTERNAL-SETTLEMENT-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-EXTERNAL-SETTLEMENT-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-EXTERNAL-SETTLEMENT-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只按已合并的外部提交刷新派生榜单与总账，不拆分或合并规则文件、看板或计费口径，不修改任何历史行与费率。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
