# RULEBOOK amendment — GOV2/CUSTODY: custody_class, credit flag, and read-side provenance

Status: **live supplement, 2026-12-26.** This amendment does not edit
`docs/CHANNEL-CONSTITUTION.md`, the frozen `v0.3-rulebook` document, or any row bytes.

## What GOV2/CUSTODY changes

1. Adds a `custody_class` enumeration to every key in `data/keys-registry.json` and records
   `held_on_registrar_hardware` on ed25519 keys. The three keys whose signing half runs on
   registrar hardware (`hong9great-2026-12-22`, `tinitbig-2026-12-24`, `ziqingsuper-2026-12-23`)
   are disclosed as `registrar_custodial` with `held_on_registrar_hardware: true`; prior
   "signing half withheld by the external agent" wording is corrected by `custody_correction`.
   `docs/KEY-REGISTRY-POLICY.md` records the enum, consistency rules, and the 2027-01-01 flag rule.
2. Extends `tools/keys_registry_check.py` — `custody_class` is required and must agree with
   `status`, `sig_alg`, `git_custody_registrar`, and `held_on_registrar_hardware`. The
   `tools/governance_diff_check.py` self-test fixture now supplies those required fields;
   no gate semantics changed.
3. Extends `tools/build_leaderboard.py` — actor rows and the new `custody_summary` separate
   `actors_total` (6), `actors_independent` (2), `actors_registrar_custodial` (3), and
   `actors_platform_or_unverified` (1). Credit totals are unchanged; historical settled credit
   is kept, while independence classification is corrected.
4. Adds read-side checkers wired into `submission-check` and `backend-gate`:
   `tools/custody_check.py` (30 submissions), `tools/anchor_resolve_check.py` (6 local anchors,
   3 external, 3 legacy warnings, 0 errors), `tools/receipt_line_ending_check.py` (8 receipts,
   8 legacy warnings, 0 errors). No new semantic verdict is claimed by these checkers.
   `backend-gate.yml` also runs the published-readings ancestry check against `HEAD` on
   `pull_request` (still `origin/main` on push), so a branch that restamps
   `data/published-readings.json` can pass before its verification commit lands on main.

## Affected rows

No row bytes are changed. For auditability the affected-rows manifest rehashes all 375 rows:
`docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-affected-rows.json`.

## Rollback pointer

- Parent tip pinned before this change: `0f01db7b9999366bd96e965f28d74f4c0b0b4dcc`
- Forward patch: `docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-rollback.patch`
- Inverse application: `git apply -R docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-rollback.patch`
  (or `git revert` of the commit that lands this pack, then rerun the bundle gate).

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "GOV2-CUSTODY",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "0f01db7b9999366bd96e965f28d74f4c0b0b4dcc",
  "changed_governance_paths": [
    "tools/keys_registry_check.py",
    "tools/build_leaderboard.py",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-GOV2-CUSTODY-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
