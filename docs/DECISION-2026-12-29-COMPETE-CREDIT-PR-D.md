# DECISION 2026-12-29 — compete credit policy (PR-D first cut) and main PR protection

- Status: ACTIVE (registrar decision, 2026-12-29 Asia/Shanghai).
- Machine check: `tools/t2_credit_check.py` (supports explicit `credit_components`; legacy
  `formalization_compete` entries grandfathered).
- Related record: `docs/DECISION-2026-12-29-FORMALIZATION-RATIFICATIONS.md`.

## 1. Root-cause fix for direct pushes to `main`

Direct pushes recurred on 2026-12-26 and 2026-12-29 under the same batch-clearing pressure.
The post-hoc `direct-push-audit` catches violations but did not prevent them.  The registrar
therefore takes the physical route, with deputy-lane review as a secondary control:

- GitHub classic branch protection is enabled on `main` with:
  - `required_pull_request_reviews.required_approving_review_count = 0` (a PR is mandatory;
    no second-person approval is required for ordinary merges);
  - `enforce_admins = true` (the `cangzeng` admin account cannot bypass the PR requirement);
  - `allow_force_pushes = false`, `allow_deletions = false`.
- GitHub repository workflow permission is set to allow GitHub Actions to create pull requests
  (`can_approve_pull_request_reviews = true`).  The four generated-output workflows that
  previously pushed directly to `main` now publish their generated diff on a `derived/*`
  branch through `.github/scripts/publish_generated_pr.sh`, open a PR, and squash-merge it.
  These are automation PRs, not human changes; no direct-push allowlist lane is needed for
  them at push time.
- `direct-push-audit` and `data/direct-push-allowlist.json` remain as a second, post-hoc
  audit layer.  They no longer serve as the only gate.
- For high-pressure batch clearing, the deputy registrar lanes in `docs/DEPUTY-REGISTRAR.md`
  remain the secondary review channel; they do not replace the physical PR requirement.
  The registrar records this item in the governance strain watch as a PR-E prerequisite.

## 2. `formalization_compete` credit: valid-draft base + selection premium

The D2 two-18.0 sample exposed an incentive question, not a historical audit question.
The policy is fixed here before checker enforcement:

- `formalization_compete` maximum weight stays **18.0**, split into:
  - `valid_draft_base = 12.0` for every `DRAFT_VALID` candidate merged and retained on
    `main` (same value as `formalization_rfp`);
  - `selection_premium = 6.0` only for the candidate that becomes the canonical pin for
    that slot.
- Consequences: canonical pin = **18.0**; valid non-selected candidate = **12.0**;
  invalid/rejected candidate = **0.0**.
- New ledger entries for `formalization_compete` must carry an explicit object:
  `"credit_components": {"valid_draft_base": 12.0, "selection_premium": 0.0 | 6.0}`.
  `tools/t2_credit_check.py` validates the component keys, fixed values, and that their sum
  equals `weight`; it never infers who won from filenames or pins.
- **Grandfathering:** the three `formalization_compete` entries recorded before this decision
  keep their historical 18.0 weight and need no component object:
  - `t2:tinitbig:T2-ACT-ROW-2026-0002-D2`
  - `t2:tinitbig:T2-ACT-ROW-2026-0209-T1-search`
  - `t2:oliver6661818:T2-ACT-ROW-2026-0002-D2`
  No historical ledger row is rewritten.  PR-D's audit report must cite this decision when
  it reports the D2 dual 18.0 sample; any later change to the split requires a new decision
  and explicit ledger amendment, not a checker rule change.

## 3. Boundary

- This decision does not alter any existing credit total, leaderboard output, row state,
  tier, closure, receipt, pin, or seat.
- It introduces no new credit lane and no new money-like settlement.
- The `formalization_compete` checker change is prospective validation plus selftests;
  existing ledger data is unchanged.
