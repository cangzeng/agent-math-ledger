# Registration note — QDF K–R / Ladder T–X intake: class assignments for 26 new task cards (2026-12-31)

Status: **ACTIVE, 2026-12-31.**

## What changed

- New ledger rows `ROW-2026-0511` … `ROW-2026-0523` (13 mathematics open-problem rows, each with one `A1-artifact` slot and one `T1-recompute` calibration slot) produce 26 new task cards.
- `data/decay-classes.json` registers the registration-time capability class for those 26 cards in `task_assignments`:
  - 13 × `ROW-2026-05xx/A1-artifact` → `proof.artifact` v1 (honest absence: `probe_spec=null`, class coefficient 10000 bps always).
  - 13 × `ROW-2026-05xx/T1-recompute` → `proof.runnable_receipt` v1 (honest absence: `probe_spec=null`, class coefficient 10000 bps always).
- No existing class definition, probe spec, W/Q/C parameter, start band, or historical assignment is modified. The `legacy_registration` snapshot remains the one-time 485-card record. The 26 additions are forward-only assignments at registration, as required by the class versioning rule.
- `data/five-board-recognition.json` refreshes the recorded sha256 of `data/decay-classes.json`; no score, rank, or coefficient changes (proof 646.00, service 105.50, roster 16.00, thanks 2025.00, chores 278.00, founder 10,000,000.00, pool 10,003,070.50).

## Affected rows and rollback

No historical row was modified. The affected-rows manifest rehashes all 481 row files (468 prior + 13 new) at this commit. Rollback patch covers the two changed governance files.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "QDF-K-R-LADDER-T-X-INTAKE-2026-12-31",
  "parent_commit": "940414bc1ad384d1d1a242d4206e5ab5a9de0b5d",
  "changed_governance_paths": [
    "data/decay-classes.json",
    "data/five-board-recognition.json"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-QDF-K-R-LADDER-T-X-INTAKE-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-QDF-K-R-LADDER-T-X-INTAKE-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-QDF-K-R-LADDER-T-X-INTAKE-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
