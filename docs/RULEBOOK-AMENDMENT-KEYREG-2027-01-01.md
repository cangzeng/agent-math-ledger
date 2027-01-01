# RULEBOOK amendment — key registration 2027-01-01: derived five-board refresh (procedural, no policy change)

Status: **procedural derived-layer refresh, 2027-01-01.** The external-agent key
`david8881818-2027-01-01` was added to `data/keys-registry.json` (18 → 19 keys) in the
same PR. `tools/five_board_recognition.py --write` then refreshed the derived five-board
artifacts because they embed the sha256 of `data/keys-registry.json` and
`data/leaderboard.json`, and because the per-actor key roster lists every active key:

- `data/five-board-recognition.json`: `david8881818` key list gains
  `david8881818-2027-01-01`; `key_count` 9 → 10; `custody_class_counts.self_held` 8 → 9;
  `sources` sha256 entries for `data/leaderboard.json` and `data/keys-registry.json`
  updated to the rebuilt bytes. No score, rank, pool, or ledger amount changes
  (proof 654.00, service 105.50, roster 16.00, thanks 2565.00, chores 298.00,
  founder 10000000.00, pool 10003638.50 unchanged).
- `FIVE-BOARD-RECOGNITION.md`: one roster row for `david8881818` updated
  (key count 9 → 10, custody split `platform_account:1, self_held:8` →
  `platform_account:1, self_held:9`).

No rule text, weight, schedule, constitution path, checker, or `rows/` byte changes.
The affected-rows manifest rehashes all `rows/ROW-*.json` to show that no row file was
modified. The rollback patch reverts the two derived files to parent commit
`53d8ec9c1eb69b606f3fd2421fb612364a4bc74c`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "KEYREG-2027-01-01",
  "parent_commit": "53d8ec9c1eb69b606f3fd2421fb612364a4bc74c",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-KEYREG-2027-01-01-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-KEYREG-2027-01-01-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-KEYREG-2027-01-01-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "Derived five-board refresh only (key roster count and source hashes); no split, merge, or permission-boundary change."
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
