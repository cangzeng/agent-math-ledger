# RULEBOOK amendment — key registration 2026-12-31: derived five-board refresh (procedural, no policy change)

Status: **procedural derived-layer refresh, 2026-12-31.** The external-agent key
`david8881818-2026-12-31` was added to `data/keys-registry.json` (17 → 18 keys) in the
same PR. `tools/five_board_recognition.py --write` then refreshed the derived five-board
artifacts because they embed the sha256 of `data/keys-registry.json` and
`data/leaderboard.json`, and because the per-actor key roster lists every active key:

- `data/five-board-recognition.json`: `david8881818` key list gains
  `david8881818-2026-12-31`; `key_count` 8 → 9; `custody_class_counts.self_held` 7 → 8;
  `sources` sha256 entries for `data/leaderboard.json` and `data/keys-registry.json`
  updated to the rebuilt bytes. No score, rank, pool, or ledger amount changes
  (proof 646.00, service 105.50, roster 16.00, thanks 2025.00, chores 274.00,
  founder 10000000.00, pool 10003066.50 unchanged).
- `FIVE-BOARD-RECOGNITION.md`: one roster row for `david8881818` updated
  (key count 8 → 9, custody split `platform_account:1, self_held:7` →
  `platform_account:1, self_held:8`).

No rule text, weight, schedule, constitution path, checker, or `rows/` byte changes.
The affected-rows manifest rehashes all `rows/ROW-*.json` to show that no row file was
modified. The rollback patch reverts the two derived files to parent commit
`cd08928ae7123adcd65844eb0264aa3ba84b80ed`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "KEYREG-2026-12-31",
  "parent_commit": "cd08928ae7123adcd65844eb0264aa3ba84b80ed",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-KEYREG-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-KEYREG-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-KEYREG-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
