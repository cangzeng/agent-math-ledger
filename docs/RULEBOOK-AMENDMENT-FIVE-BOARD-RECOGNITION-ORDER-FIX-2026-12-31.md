# RULEBOOK amendment — FIVE-BOARD-RECOGNITION order fix: rank output order and validation

Status: **derived-layer correction, 2026-12-31.** This amendment fixes rank ordering in
`tools/five_board_recognition.py` so scored boards and the unified non-financial
ranking pool emit entries sorted by rank, and adds machine validation that ranks are
1..n in non-increasing effective-point order. Regenerates
`FIVE-BOARD-RECOGNITION.md` and `data/five-board-recognition.json`. It changes no row
bytes, no settlement leaderboard values, no progress-board values, no profile values,
no decay policy, no ledgers, and no financial boundary.

## 1. What changes

1. `rank_entries()` now returns the sorted list; proof/service/thanks/chores entries
   and the unified ranking pool are emitted in rank order instead of insertion order.
2. `validate_output()` rejects any scored board or ranking pool whose rank sequence is
   not 1..n or whose effective points increase by rank.
3. The selftest asserts rank order for all scored boards and the ranking pool.
4. `FIVE-BOARD-RECOGNITION.md` and `data/five-board-recognition.json` are regenerated
   with identical totals (proof 646, service 5, roster 8 non-scoring, thanks 8,
   chores 274, pool 933 at epoch 0) but correct row order.

## 2. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-RECOGNITION-ORDER-FIX-2026-12-31",
  "parent_commit": "f9625f3805981f6ba440a9cb23c7fc0d0f45f9a6",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json",
    "tools/five_board_recognition.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-ORDER-FIX-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-ORDER-FIX-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-ORDER-FIX-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
