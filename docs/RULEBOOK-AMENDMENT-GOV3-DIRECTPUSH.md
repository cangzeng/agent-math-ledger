# RULEBOOK amendment — GOV3/DIRECTPUSH: direct-push allowlist, post-hoc attestation

Status: **live supplement, 2026-12-26.** This amendment does not edit
`docs/CHANNEL-CONSTITUTION.md`, the frozen `v0.3-rulebook`, any row bytes, or any
leaderboard inputs. Motivation: preventive hardening of the direct-push boundary.

## 1. Boundary

Direct pushes to `main` are closed by default. Three layers are recognised:

1. **T2-data content lane** — only `submissions/t2/**`, and every touched submission
   must pass `tools/t2_data_submission_check.py` (`state=DATA_SUBMISSION_WELL_FORMED`)
   on the pushed tree. This is the shape gate only: it does not accept a card, change
   a tier, or create a receipt.
2. **Machine-derived lanes** — one closed lane per bot workflow, each with its own
   exact output path list, `github-actions[bot]` identity, and fixed commit subject.
   The lanes are recorded separately in `data/direct-push-allowlist.json`; they are
   not merged into one generic "bot" lane.
3. **Everything else** — must arrive through a PR that passes the normal gates.

`data/direct-push-allowlist.json` is the single machine-readable source for lane
paths, actors, commit-subject patterns, and T2 validation. The amendment and the
checker both read/reference the same file; no second prose copy of the allowlist is
authoritative.

## 2. Checker semantics

`tools/direct_push_whitelist_check.py` is a **post-hoc attestation**, not a pre-push
gate. GitHub classic branch protection cannot enforce a path-level allowlist, so a
push can land before any check runs. `direct-push-audit.yml` audits the first-parent
range `github.event.before..github.sha` after every push to `main`:

- PR-integrated commits (merge commits from pull requests and GitHub squash commits)
  are skipped;
- every remaining first-parent commit must match exactly one closed allowlist lane;
- T2-data commits must additionally pass the shape checker for every touched
  submission;
- a violation fails the workflow, writes a machine-readable audit report, opens an
  incident issue as the incident receipt, and emits the exact
  `git revert --no-edit ...` command. The remedy semantics are: **violation ⇒ revert
  plus incident receipt**. The checker does not claim to intercept or block the push.

`tools/direct_push_whitelist_check.py --selftest` covers accepted T2 data, accepted
machine-derived output, out-of-lane direct edits, bot path escapes, PR squash skips,
broken T2 manifests, and T2 evidence hash drift. The selftest runs in
`backend-gate` as step 26 and in `direct-push-audit.yml`.

## 3. Bundle

- **Amendment receipt**: this file.
- **Affected list**: `data/direct-push-allowlist.json` (lane and path universe; no row
  bytes are changed by this amendment).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-GOV3-DIRECTPUSH-rollback.patch`.
- **Parent tip pinned before this change**:
  `7b296e861ac63aa570622e271456874d6d103230`.
- **Forward patch**: `docs/RULEBOOK-AMENDMENT-GOV3-DIRECTPUSH-rollback.patch`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-GOV3-DIRECTPUSH-rollback.patch`
  (or `git revert` of the commit that lands this pack, then rerun the bundle gate).

## 4. Affected rows

No row bytes, tier labels, receipts, or leaderboard inputs change. The affected list is
the allowlist itself, above.