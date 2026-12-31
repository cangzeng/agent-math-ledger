# RULEBOOK amendment — FIVE-BOARD capability decay scope fix: only proof and thanks decay

Status: **derived-layer scope fix, 2026-12-31.** User clarified that capability decay (scores shrinking as compute/AI capability grows) is meaningful only for the proof board and the thanks board. The previous v2 applied the decay factor uniformly to all five boards and the founder grant, which wrongly shrank service, roster, chores and the founder grant. This amendment changes the decay scope to **proof + thanks only** and regenerates `FIVE-BOARD-RECOGNITION.md` / `data/five-board-recognition.json` (`aml-five-board-recognition/v3`). No row bytes, no settlement leaderboard values, no progress-board values, no profiles, no financial boundary, and no scoring weights change.

## 1. What changes

1. `data/capability-decay.json`: `applies_to_boards=["proof","thanks"]`, `excluded_boards=["service","roster","chores"]`, `founder_grant_decays=false`; rules rewritten so the clock and hard-probe halvings apply only to proof and thanks.
2. `tools/five_board_recognition.py` v3:
   - proof and thanks use `decay_factor_bps = floor(clock_factor_bps * probe_factor_bps / 10000)`;
   - service, roster, chores and `founder_grant` use a fixed factor of 10000 bps (no decay);
   - validation rejects any decay scope other than proof+thanks / service+roster+chores excluded, and rejects founder decay or decay of non-scoped boards;
   - selftest asserts clock halving and probe halving shrink only proof and thanks, while service, roster, chores and founder stay unchanged, including at probe factor 0;
   - output schema bumped to `aml-five-board-recognition/v3`.
3. Current outputs (2026-12-31): proof 323.00/646.00 and thanks 1012.50/2025.00 are halved (factor 5000 bps); service 211.00/211.00, roster 16.00/16.00, chores 274.00/274.00, founder 10,000,000.00/10,000,000.00 are unchanged. Unified ranking pool: base 10,003,172.00, effective 10,001,836.50.
4. `docs/CONTRIBUTION-RECOGNITION.md` updated to state the scoped decay, non-decaying boards, non-decaying founder grant, and current numbers.

## 2. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-DECAY-SCOPE-2026-12-31",
  "parent_commit": "a9d2996774bbe58b470a4b2a192af71abd4e8fd1",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/capability-decay.json",
    "data/five-board-recognition.json",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "tools/five_board_recognition.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-DECAY-SCOPE-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-DECAY-SCOPE-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-DECAY-SCOPE-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
