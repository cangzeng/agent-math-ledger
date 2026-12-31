# RULEBOOK amendment — FIVE-BOARD v4: halved service rates, single score column, grandfather current scores, 10-day future-award discount

Status: **derived-layer scoring-schedule fix, 2026-12-31.** Implements three user instructions: (1) halve all 勤务榜 service rates; (2) current proof/thanks scores must not be reduced, and the dual "当前有效分" column is removed; (3) future awards on proof/thanks boards receive a forward-looking discount: every 10 days from 2026-12-31, new awards are worth 99.5%, then 99.0%, then 98.5%… (0.5 percentage point step per 10 days), preserving already-earned scores for current agents. No row bytes, settlement leaderboard values, progress-board values, profiles, or financial boundary change.

## 1. What changes

1. **勤务榜费率全部砍半** (`data/service-ledger.json`): weights are now merged PR 5 points each, registrar duty day 1.5 points, outreach artifact 2.5 points, roster processing 0.5 points (previously 10 / 3 / 5 / 1). All 23 entries updated; service total is now 105.50 (2026-12-31 51.50, 2026-12-30 51.50, 2026-12-25 2.50).
2. **Single score column, current scores grandfathered** (`FIVE-BOARD-RECOGNITION.md`, `data/five-board-recognition.json`, schema `aml-five-board-recognition/v4`): every board and the unified pool show only `得分` / `points`; no `base_points` / `effective_points` / `当前有效分` columns. Current proof 646.00 and thanks 2025.00 remain full value.
3. **Forward-looking capability discount** (`data/capability-decay.json`, schema `aml-capability-decay/v2`): `reference_date=2026-12-31`, `period_days=10`, `period_step_bps=50`, `apply_to=future_awards_only`, `current_scores_grandfathered=true`, `applies_to_boards=["proof","thanks"]`, `excluded_boards=["service","roster","chores"]`, `founder_grant_decays=false`. Formula: `future_award_factor_bps(date) = max(0, 10000 - 50 * floor(max(0, date - reference_date) / 10 days))`. New proof/thanks awards dated 2027-01-10 or later get 99.5%, 2027-01-20 or later 99.0%, 2027-01-30 or later 98.5%, etc. Existing entries dated on or before 2026-12-31 stay 100%. Service, roster, chores and founder_grant never discount.
4. **Tool and selftest** (`tools/five_board_recognition.py` v4): supports decimal service weights (e.g., 1.5), applies the award-date factor per thanks entry, validates schedule dates/factors and rejects legacy dual-score keys, non-proof/thanks decay scope, and weight mismatches. Selftest asserts current entries stay full while a future thanks entry at +10 days receives 99.5% (20 -> 19.9).
5. **Current generated totals**: proof 646.00, service 105.50, roster 16.00, thanks 2025.00, chores 274.00, founder 10,000,000.00, unified ranking pool 10,003,066.50. `docs/CONTRIBUTION-RECOGNITION.md` synchronized.

## 2. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-AWARD-SCHEDULE-2026-12-31",
  "parent_commit": "6eb8ec14e20ac7e27b5df1f027924f4c907be1bd",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/capability-decay.json",
    "data/five-board-recognition.json",
    "data/service-ledger.json",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "tools/five_board_recognition.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-AWARD-SCHEDULE-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-AWARD-SCHEDULE-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-AWARD-SCHEDULE-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
