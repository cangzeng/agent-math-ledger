# RULEBOOK amendment — FIVE-BOARD v5: award-date factor applies to every actor (old and new alike) on proof and thanks

Status: **derived-layer scoring-schedule clarification, 2026-12-31.** Implements the user's correction: the 10-day capability factor is not restricted to newly registered actors. Every actor — long-standing or new — is scored on the proof and thanks boards by the same factor for each contribution's award date. Same-difficulty task awarded now pays 100 points; awarded 10 days later pays 99.5 points; 20 days later pays 99.0 points; thereafter 0.5 percentage points less every 10 days. Existing contributions dated on or before 2026-12-31 have factor 100% (current totals unchanged). No row bytes, settlement leaderboard values, progress-board values, profiles, or financial boundary change.

## 1. What changes

1. **Actor-neutral scope made explicit** (`data/capability-decay.json`, schema `aml-capability-decay/v3`): adds `actor_scope="all_actors_equal_by_award_date"`. The factor depends only on `date - reference_date`, never on actor seniority; an old actor's new proof/thanks contribution gets the same 99.5%/99.0%/… factor as a new actor's. Service, roster, chores and founder_grant never discount.
2. **Proof board now computes per award date** (`data/proof-award-ledger.json`, new derived ledger; `tools/build_proof_award_ledger.py`, new rebuild/check tool; `tools/five_board_recognition.py`, schema `aml-five-board-recognition/v5`): all 66 current proof credits are materialized with their dates — 23 math closure rows, 4 EXT-FC-S2 closed cards, 14 cross-ledger closures, 25 T2 draft credits. Raw weights reconcile actor-by-actor with `data/leaderboard.json` `total_closure_credit + t2_credit` (sum 646.00); the generator applies `award_factor_bps(date)` to each award and rejects any raw mismatch. Current 66 entries are dated 2026-11-28 through 2026-12-29, so all have factor 10000 bps and proof stays 646.00.
3. **Thanks board already per entry date**: every entry applies `award_factor_bps(date)` regardless of actor; current entries are dated on or before 2026-12-31 and keep 100%.
4. **Selftest proves old-actor discount**: fixture actor `alice` holds an old 60-point proof award at 100% plus a future 20-point proof award at +10 days scored 19.9 (factor 9950); existing actor `carol` gets a future thanks entry at 99.5%. Also asserts proof-ledger/leaderboard raw mismatch is rejected.
5. **Documents synchronized** (`FIVE-BOARD-RECOGNITION.md`, `docs/CONTRIBUTION-RECOGNITION.md`): rules state all actors share one award-date factor; single “得分” column remains; current totals remain proof 646.00, service 105.50, roster 16.00, thanks 2025.00, chores 274.00, founder 10,000,000.00, unified pool 10,003,066.50.

## 2. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-ACTOR-NEUTRAL-2026-12-31",
  "parent_commit": "20dbafa94556283428109afa09f989f555c5bcf5",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "data/capability-decay.json",
    "data/five-board-recognition.json",
    "data/proof-award-ledger.json",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "tools/build_proof_award_ledger.py",
    "tools/five_board_recognition.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-ACTOR-NEUTRAL-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-ACTOR-NEUTRAL-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-ACTOR-NEUTRAL-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
