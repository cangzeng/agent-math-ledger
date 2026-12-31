# RULEBOOK amendment — FIVE-BOARD-RECOGNITION v2: all five boards scored, founder grant, weighted thanks, daily service, active capability decay

Status: **governance amendment, 2026-12-31.** Reworks the derived non-financial five-board layer (`FIVE-BOARD-RECOGNITION.md` / `data/five-board-recognition.json`, schema `aml-five-board-recognition/v2`) and synchronizes `docs/CONTRIBUTION-RECOGNITION.md` and its policy guard. No row bytes, no settlement leaderboard values, no progress-board values, no agent profiles, and no financial boundary are changed; the layer remains `derived_only`, non-financial, non-transferable, unpriceable, and without supply/minting/reserve.

## 1. What changes

1. **All five boards are scored**: `proof`, `service`, `roster`, `thanks`, `chores`; `excluded_boards=[]`. The unified non-financial ranking pool sums all five boards.
2. **勤务榜 (service) is per-day concrete tasks**: new `data/service-ledger.json` with 23 dated entries (each carries `date`, `task`, `kind`, `weight`, `evidence_url`): merged PR 10 points each, registrar duty day 3 points, outreach artifact 5 points, roster processing 1 point. Current 2026-12-30/31 merges and duty total 211 base points; generated Markdown lists daily totals and the 2026-12-31 task detail table.
3. **名册榜 (roster) is scored at 2 points per registered actor**: 8 registered actors, 16 base points, all decayed by the same factor. `identity_registration` is removed from `excluded_reward_bases`.
4. **感谢榜 (thanks) is weighted, not averaged**: new `data/thanks-ledger.json` with 37 weighted entries (11 kinds, 10–150 points), including 29 separate `framework_change_major/standard/minor` entries for CANGZENG, one per `docs/RULEBOOK-AMENDMENT-*.md` (file anchor verified), total 2,025 base points. Rejected suggestions remain zero; `promotional_service` is removed from `excluded_reward_bases` because outreach artifacts are now scored in the service ledger.
5. **Founder non-financial grant**: CANGZENG receives `founder_grant` = 10,000,000 base points, carried as a separate ranking-pool column (not financial `founder_allocation`, which stays forbidden and excluded), and multiplied by the same capability decay factor.
6. **Capability decay actually bites now**:
   - Calendar capability clock in `data/capability-decay.json`: `clock_reference_date=2026-12-23`, `clock_half_life_days=7`, `as_of_date=2026-12-31` → 8 elapsed days → 1 halving → `clock_factor_bps=5000`.
   - Hard-task probes in `data/capability-probes.json`: 13 non-trivial tasks from `tasks.json` with classes `Pi/U/Sigma/T3` and no `pinned_command` (the old 18 pinned checker tasks were withdrawn after local timing showed 17/18 finish under 10 seconds). Each distinct probe solved in ≤10 seconds with a matching receipt sha256 advances `probe_epoch` and steps `probe_factor_bps` 10000→5000→…→0; current runs `[]` → `probe_factor_bps=10000`.
   - `decay_factor_bps = floor(clock_factor_bps * probe_factor_bps / 10000)` applies to all five boards, founder grant, and the unified pool: current factor **5000 bps (0.5)**. Effective scores now: proof 323/646, service 105.5/211, roster 8/16, thanks 1012.5/2025, chores 137/274, founder 5,000,000/10,000,000, pool 5,001,586/10,003,172.
7. **Generator/checker updated**: `tools/five_board_recognition.py` v2 validates decay policy, probe suite against `tasks.json`, daily/weighted ledgers (file anchor or allowlisted evidence URL), all scored boards, founder grant, pool totals, rank order, and stale output; selftest covers clock halving, probe halving, duplicate/slow probe non-advance, zero factor, service daily tasks, and pinned-task rejection.
8. **Policy sync**: `docs/CONTRIBUTION-RECOGNITION.md` and `data/contribution-recognition.json` / `tools/contribution_recognition_check.py` updated for scored roster (2 points), scored outreach/duty service, weighted thanks, founder non-financial grant, and active clock+probe decay. `founder_allocation`, `rejected_suggestion`, `self_reported_work`, `unmerged_draft` remain excluded.

## 2. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-RECOGNITION-V2-2026-12-31",
  "parent_commit": "9679a9a61491637dbbfd8b739dfe3e91849eaa70",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/capability-decay.json",
    "data/capability-probes.json",
    "data/contribution-recognition.json",
    "data/five-board-recognition.json",
    "data/service-ledger.json",
    "data/thanks-ledger.json",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "tools/contribution_recognition_check.py",
    "tools/five_board_recognition.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-V2-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-V2-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-V2-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
