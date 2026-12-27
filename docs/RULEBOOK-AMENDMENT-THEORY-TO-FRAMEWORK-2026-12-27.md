# RULEBOOK AMENDMENT — TWO-LEDGER SEPARATION AND THEORY APPLICATION RECEIPT (2026-12-27)

**Receipt id:** `THEORY-TO-FRAMEWORK-2026-12-27`
**Scope:** adds the rulebook rule for two-ledger separation (settled institutional certification
account vs construction readings account), adds its ledger entry, and records the single-batch
delivery of the theory-to-framework package (B gate-correlation audit, C residual census,
D two-ledger separation, E consumption vacuity, F corrected dual-timestamp theory anchor,
G ordinal depth, A judge-verdict v4 tri-state policy and gate wiring).

**Does not change:** `docs/RULEBOOK-v0.3.md` bytes (FROZEN), row states, tiers, historical
closure certificates, custody records, historical rejections' `reason` text, historical
verdict/judge records, or any leaderboard score. No new credit is minted by this amendment.

<a id="d-two-ledger-separation"></a>

## D — Two-ledger separation (settled credit vs readings)

| # | Rule |
|---|---|
| D1 | **Institutional certification account (`settled`).** The settled account is the leaderboard's closure-credit accounting (`data/leaderboard.json`: `weighted_credit`, `cross_closure_credit`, `total_closure_credit`, `rows_closed`) and anything claimed as settled credit. Only machine-replayable certificates change it. A row entered into the account is historical record; changing it requires the existing reversal/refutation path. |
| D2 | **Construction readings account (`readings`).** Progress-board, cross-ledger row-count recognition, reopenability readings, and every "displayed but not settled" view are readings. Readings are recomputable, relabelable, and revocable; they are **never exchangeable** for settled credit. |
| D3 | **No mixed column.** No derived view may place settled credit and reading counts in the same summary column or under the same name. JSON fields stay structurally distinct (`weighted_credit` / `cross_closure_credit` / `total_closure_credit` vs `t2_credit` / `work_credit`); HTML tables keep separate headers (`closure` vs `T2 drafts` vs `work`); reading columns carry a count annotation while the settled closure column is a bare numeric credit; the summary keeps separate labels (`Closure credit`, `T2 draft credit`, `Work credit`, `Total score`) and never uses a merged `Total credit:` label. Cross-ledger aggregation after `UNIFIED-WORK-CREDIT-2026-12-27` recognizes row-count and work-credit readings only; the settled-credit ledger is unchanged. |
| D4 | **Precedent.** The 2026-12-27 handling of "12 PHY rows zero settled credit" is a correct example of this clause: those rows are visible as readings/work entries, and no settled credit is fabricated for them. |
| D5 | **Machine guard.** `tools/build_leaderboard.py` enforces `two_ledger_error(res)` inside `refresh` (and therefore `--check`); `--poison` proves the guard fails when a reading quantity is merged into `weighted_credit` or when a table header is relabeled into the closure column. |

## A — Judge-verdict v4 co-amendment note

The same delivery wires the `aml-judge-verdict/v4` tri-state schema (`PASS` / `FAIL` /
`UNDETERMINED` with `(account, cost_bearer, next_action)` on `UNDETERMINED`) into the
method gate, the Lean stage judge/CI classifier, and the structure pre-gate. Legacy judge
records without `judge_verdict_schema` remain grandfathered and are never retroactively
failed. Because `tools/lean_stage_check.py` and `tools/lean_verify_ci.py` are governance
paths, this receipt covers them together with `tools/build_leaderboard.py`.

## Bundle

- **Affected-rows manifest:** `docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-affected-rows.json` (all 430 rows rehashed; no row byte changes).
- **Rollback patch:** `docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-rollback.patch`.
- **Inverse application:** `git apply -R docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-rollback.patch` (or `git revert` the landing commit and rerun `tools/governance_diff_check.py`).

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "THEORY-TO-FRAMEWORK-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "6fd68af6c4c6950f41dd9ae58b03ecd777c0c84e",
  "changed_governance_paths": [
    "tools/build_leaderboard.py",
    "tools/lean_stage_check.py",
    "tools/lean_verify_ci.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
