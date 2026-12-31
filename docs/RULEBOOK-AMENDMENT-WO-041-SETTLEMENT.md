# RULEBOOK amendment — WO-041 settlement: derived five-board refresh (procedural, no policy change)

Status: **procedural derived-layer refresh, 2026-12-31.** OLIVER's merged WO-041 run receipt
`ROW-2026-0454/T1-recompute` is settled as reproduction work credit (4.0) in
`data/global-credit-ledger.json` (work entries 70 → 71, work credit 274.0 → 278.0).
`tools/build_leaderboard.py` and `tools/five_board_recognition.py --write` refreshed the
derived views because they embed the rebuilt ledger and leaderboard bytes:

- `data/five-board-recognition.json`: `oliver6661818` chores credit 82.00 → 86.00 (22 → 23
  entries), chores total 274.00 → 278.00, combined total 118.00 → 122.00; leaderboard
  `total_score` 920.0 → 924.0 and `work_credit_total` 274.0 → 278.0; source sha256 entries
  for `data/global-credit-ledger.json`, `data/leaderboard.json`, `data/five-board-recognition.json`
  inputs updated to the rebuilt bytes. No rule text, weight, decay schedule, or ledger
  amount outside the settled WO-041 entry changes (proof 646.00, service 105.50, roster
  16.00, thanks 2025.00, founder 10000000.00; pool 10003066.50 → 10003070.50).
- `FIVE-BOARD-RECOGNITION.md`: chores total row, chores per-actor row, combined board row,
  and total ledger reconciliation updated to match the derived JSON.

No rule text, weight, schedule, constitution path, checker, or `rows/` byte changes.
The affected-rows manifest rehashes all `rows/ROW-*.json` to show that no row file was
modified. The rollback patch reverts the two derived files to parent commit
`2e4fa0e2954a9043c40b20c1f3bd4d4a8ab30816`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "WO-041-SETTLEMENT",
  "parent_commit": "2e4fa0e2954a9043c40b20c1f3bd4d4a8ab30816",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-WO-041-SETTLEMENT-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-WO-041-SETTLEMENT-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-WO-041-SETTLEMENT-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
