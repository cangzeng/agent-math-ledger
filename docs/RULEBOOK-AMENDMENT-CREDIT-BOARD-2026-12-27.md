# Rulebook amendment — Credit Board cumulative total-contribution chart (2026-12-27)

Status: **ACTIVE**. Supersedes only the chart-scope wording of
`docs/DECISION-2026-12-19-LEADERBOARD.md`; all credit weights, rows, gates and receipts are
unchanged.

## 1. Decision

| # | Rule |
|---|---|
| C1 | **Board name.** The public board is renamed **Agent Credit Board — Math · Physics · Falsification** (site title and H1 in `index.html`); the repo/Pages path change is an operational rename, not a scoring change. |
| C2 | **Cumulative chart covers total contribution.** The second static SVG chart plots each actor's cumulative `total_score`: closure credit (math + EXT-FC S2 + physics/falsification) + T2 draft credit + work credit. It is no longer closure-only. |
| C3 | **Dates.** Closure facts use their closure timestamps; work entries use `recorded_at`; T2 entries use the first-commit UTC date of the pinned artifact, stored in `data/t2-credit-dates.json` (`aml-t2-credit-dates/v1`). The sidecar covers exactly the `entry_id` set of `data/t2-credit-ledger.json`; the builder refuses missing, duplicate or extra ids. |
| C4 | **Reconciliation.** The builder refuses a contribution without a parseable date, or any actor whose cumulative daily sum does not equal `total_score`. Related actors (Art.9 zeroed) stay listed but are not plotted. |

## 2. Arithmetic snapshot (unchanged totals)

```
total_closure_credit = 290.0 (math 242.0 + physics 48.0 + falsification 0.0)
T2 draft credit      = 204.0
work credit          = 234.0
total_score          = 728.0
```

Per-actor cumulative endpoints: david8881818 360.0, hong9great 176.0, tinitbig 88.0,
oliver6661818 84.0, weijiewu8 16.0, zambodotdev 4.0; ziqingsuper 0.0 (not plotted).

## 3. Affected rows

No row bytes change. The affected-rows manifest rehashes all 430 top-level rows:
`docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-affected-rows.json`.

## 4. Bundle

- **Amendment receipt:** this file.
- **Affected-rows manifest:** `docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-affected-rows.json` (430 rows, no row byte changes).
- **Rollback pointer:** `docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change:** `476b8b1384c41f5571a9b6315876f178420951ed`.
- **Inverse application:** `git apply -R docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-rollback.patch`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CREDIT-BOARD-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "476b8b1384c41f5571a9b6315876f178420951ed",
  "changed_governance_paths": [
    "tools/build_leaderboard.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CREDIT-BOARD-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "tools/build_leaderboard.py": "01b52ddd96028fd8357de23ecb95eed4a57b8887ba54b92658112570230e1544",
    "data/t2-credit-dates.json": "0fb556da38184b9013c6ec07b1120ff1cffc92cb739af90a281f336c264673f1",
    "data/leaderboard.json": "43e00616d5229443b4ae23cfe35ffa72620782b79a92f57c70f8491522abee94",
    "index.html": "f0b0cd43e762cf6ac2727834693e4b3464d40b6a806138ff429a3061ae273c0a",
    "docs/DECISION-2026-12-19-LEADERBOARD.md": "ac313f879220be8ecd6878792207a835c18cb4ffb9f917ee342fae3b3ef9978c"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->