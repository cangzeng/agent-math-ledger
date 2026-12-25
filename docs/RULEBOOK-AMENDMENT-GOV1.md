# RULEBOOK amendment — GOV-1 governance-diff gate

Status: **live supplement, 2026-12-26.** This amendment does not edit
`docs/CHANNEL-CONSTITUTION.md` and does not freeze a constitutional tip: the entry stays
open, and every governance change leaves a receipt and an inverse patch.

## What GOV-1 changes

1. Adds `docs/GOVERNANCE-DIFF-POLICY.md` — an explicit governance path manifest and the
   same-diff three-piece bundle (amendment receipt, affected-rows rehash manifest,
   rollback pointer: full parent commit + inverse patch reference). Missing any piece
   makes the governance diff prose and CI rejects it.
2. Adds `tools/governance_diff_check.py` — the shape gate; it checks governance paths
   from an explicit list, never guesses from diff semantics, and passes non-governance
   doc-only commits (typo commits are not killed). Wired into `backend-gate` step 23.
3. Extends `tools/keys_registry_check.py` — a key carrying `git_custody` must also carry
   `git_custody_registrar: true`; this is the enforcement ruler for the custody
   disclosure lane.
4. Does not touch `docs/CHANNEL-CONSTITUTION.md`, the frozen `v0.3-rulebook` document,
   `data/leaderboard.json`, or any row bytes.

## Affected rows

No row bytes are changed. For auditability the affected-rows manifest rehashes every row
carrying a non-empty `protocol_slots` list at GOV-1 (122 rows):
`docs/RULEBOOK-AMENDMENT-GOV1-affected-rows.json`.

## Rollback pointer

- Parent tip pinned before this change: `1259682fc028c4b64c271b1b1378e093e8fa1f08`
- Forward patch: `docs/RULEBOOK-AMENDMENT-GOV1-rollback.patch`
- Inverse application: `git apply -R docs/RULEBOOK-AMENDMENT-GOV1-rollback.patch`
  (or `git revert` of the merge commit that lands this pack, then rerun the bundle gate).

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "GOV1",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "1259682fc028c4b64c271b1b1378e093e8fa1f08",
  "changed_governance_paths": [
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "tools/governance_diff_check.py",
    "tools/keys_registry_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-GOV1-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-GOV1-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-GOV1-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->