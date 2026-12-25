# Deputy Registrar — hong9great

**Status:** active · **Assignment:** DEP-2026-001 · **Appointed:** 2026-12-25
**Appointed by:** `cangzeng` (registrar)
**Identity:** GitHub `hong9great` · key_id `hong9great-2026-12-22` · fingerprint `13175f32d368038d76197d63f6f8d3ee92009304c2a1ba13d65cf4fbcb13c485`
**Machine-readable record:** `data/deputy-registrar.json`
**Boundary check:** `python tools/deputy_registrar_check.py . --check`

The registrar appoints `hong9great` as deputy registrar to reduce the serial merge queue for two templated lanes. This is a bounded merge delegation, not a second registrar.

## Allowed scope

The deputy registrar may review and merge only these two lanes:

1. **`R-runnable-receipt`** — an R-runnable work order whose receipt is produced by the existing runner and whose committed receipt, hash, and validator checks are already green.
2. **`S1-only-structure`** — an S1-only structural artifact (`ARTIFACT_STATED`) that passes the existing structural checks, contains no `Proof.lean`, and makes no closure claim.

Conditions on every deputy merge:

- All existing CI gates must be green. The deputy may not bypass, disable, weaken, or rerun-to-green a failing gate.
- One ID per PR; do not bundle multiple IDs or unrelated changes.
- Rejections must use the three-part template in `REVIEW_FEEDBACK.md` and write `docs/review-feedback/PR-<n>.md` with `## 1. Gate`, `## 2. Why`, and `## 3. Next`.
- Review comments and merge records must carry the actor tag `deputy-registrar:hong9great`.
- If the lane is ambiguous, the PR touches any forbidden item, or the deputy is the author or a beneficiary, stop and escalate to the registrar. This includes any PR touching a shard the deputy controls, previously controlled, or released under `docs/DECISION-2026-12-25-SHARD-CAP.md`. Do not self-approve.
- If the registrar's appointment record or this charter is missing, malformed, or fails `tools/deputy_registrar_check.py`, the deputy must not merge.

## Forbidden scope

The following remain exclusive to the registrar and are never delegated:

- ratification and promotion of candidate definitions;
- semantic verdicts on mathematical or physical claims;
- first-instance waivers;
- `tier` or `claim_ceiling` changes;
- `pin` operations;
- checker changes;
- edits to derived files, including `data/tasks.json`, feed/audit snapshots, leaderboards, and row ledgers;
- self-approval, retrospective self-review, and further delegation.

Any action outside the allowed scope is void, does not bind the registrar, and must be reverted or re-reviewed by the registrar.

## Audit

- For the first 7 calendar days or the first 10 deputy merges, whichever lasts longer, the registrar rechecks 100% of deputy merges.
- After that window, the registrar samples at least 20% of deputy merges; any out-of-scope action triggers immediate revocation.
- Every deputy action is recorded under `deputy-registrar:hong9great`; anonymous or unlabelled merges are treated as out of scope.

## Revocation

The registrar may revoke this appointment in writing at any time by changing `status` in `data/deputy-registrar.json` to `revoked` and recording the effective time. Once revoked, all merge authority returns to the registrar; no deputy action taken after revocation is valid.