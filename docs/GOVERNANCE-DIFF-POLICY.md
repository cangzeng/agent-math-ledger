# GOVERNANCE-DIFF-POLICY — 治理 diff 也是工件

Status: live policy, 2026-12-26. First receipt: `docs/RULEBOOK-AMENDMENT-GOV1.md`.

This policy closes the governance-layer gap behind the prose-zero-weight rule: verdicts
were machine-checked, but choices about certificate shape, row inclusion, and the
constitution itself could still arrive as prose in a merge commit. From GOV-1 onward a
governance diff is a workpiece with the same machine-checkable shape as any other
certificate. `docs/CHANNEL-CONSTITUTION.md` is **not** amended and no tip is frozen.

## 1. Scope — explicit path manifest

The scope is the explicit list `GOVERNANCE_PATHS` in `tools/governance_diff_check.py`
(the checker manifest, not a diff-semantic guess). At GOV-1 the list is:

- `docs/CHANNEL-CONSTITUTION.md`
- `docs/GOVERNANCE-DIFF-POLICY.md`
- `docs/RULEBOOK-v0.3.md`
- `checker/check_register_v03.py`
- `tools/governance_diff_check.py`
- `tools/keys_registry_check.py`
- `tools/build_leaderboard.py`
- `registry/backend-scope.json`
- `registry/gate-baseline.json`

Amendment receipts (`docs/RULEBOOK-AMENDMENT-*.md`) and ordinary rows, submissions,
proposals, and documentation outside the manifest do not by themselves trigger this
gate. A typo-only commit to an ordinary doc must not be killed.

## 2. Merge threshold — three pieces in the same diff

A diff touching any path in `GOVERNANCE_PATHS` is a governance diff only if the same
diff carries all three pieces:

1. **Amendment receipt** — a changed `docs/RULEBOOK-AMENDMENT-*.md` containing a fenced
   JSON block between `<!-- GOVERNANCE-RECEIPT-BEGIN -->` and
   `<!-- GOVERNANCE-RECEIPT-END -->`. The block names `receipt_id`, full 40-hex
   `parent_commit`, the exact `changed_governance_paths` covered by this receipt,
   `affected_rows_manifest`, `rollback_patch`, and `rollback_command`.
2. **Affected-rows rehash manifest** — a changed JSON file referenced by the receipt,
   with `rows: [{path, sha256}]` for the rows affected by the governance change. Every
   `sha256` must equal the row bytes at the merge candidate.
3. **Rollback pointer** — a changed non-empty patch file referenced by the receipt plus
   a `rollback_command` that names that patch; `parent_commit` must be a full 40-hex
   ancestor of the base commit and must not be the checked commit itself.

Missing any one of the three makes the governance merge **prose**: it does not bind the
judgment layer and CI rejects it. This is the governance-layer reading of the existing
"散文零效力" rule.

## 3. Entry stays open; every entry leaves a fingerprint

There is no frozen constitution tip and no one-way ratification switch. Each governance
change pins its parent tip and records an inverse patch; a later change can amend or
revert through the same three-piece gate, leaving a new receipt. The gate is enforced in
`backend-gate` and its self-test must be able to fail.

## 4. Custody registry field enforcement

For `data/keys-registry.json`, a key record that carries `git_custody` must also carry
`git_custody_registrar: true`. This single field check is the enforcement ruler for the
custody disclosure lane; adding or removing it is enforced by
`tools/keys_registry_check.py` (in the scope manifest above).

## 5. First example

`docs/RULEBOOK-AMENDMENT-GOV1.md` is the first receipt. It changes no row bytes; its
affected-rows manifest rehashes every row carrying a non-empty `protocol_slots` list at
GOV-1, so the audit surface is explicit rather than implied.