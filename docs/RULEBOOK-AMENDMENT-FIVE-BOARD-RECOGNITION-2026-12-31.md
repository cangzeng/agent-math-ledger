# RULEBOOK amendment — FIVE-BOARD-RECOGNITION: five boards, capability decay, non-financial ranking pool

Status: **live derived recognition layer, 2026-12-31.** This amendment adds the
generated five-board view `FIVE-BOARD-RECOGNITION.md` and its machine-readable twin
`data/five-board-recognition.json` (`aml-five-board-recognition/v1`), together with
their source ledgers and policy files: `data/capability-decay.json`,
`data/capability-probes.json`, `data/service-ledger.json`,
`data/thanks-ledger.json`, and `tools/five_board_recognition.py`. It adds these
paths (plus the updated `docs/CONTRIBUTION-RECOGNITION.md`,
`docs/GOVERNANCE-DIFF-POLICY.md`, and `tools/governance_diff_check.py`) to the
explicit `GOVERNANCE_PATHS` manifest. It changes no row bytes, no settlement
leaderboard values, no progress-board values, no profile values, and creates no
coin, equity, transferable balance, price, reserve pool, or mint.

## 1. What FIVE-BOARD-RECOGNITION adds

1. **Actual five boards** — proof (`leaderboard total_closure_credit + t2_credit`),
   service (`data/service-ledger.json` documented service artifacts), roster
   (registered actors, explicitly non-scoring), thanks (`data/thanks-ledger.json`
   documented external acknowledgments; rejected suggestions are zero), and chores
   (`leaderboard work_credit`). Every entry carries a resolvable evidence reference
   or is marked non-scoring in the roster board.
2. **Capability decay on all scored boards** — `data/capability-decay.json` fixes
   the shared 10-second fast-solve rule and the bps table (10000 → 5000 → ... → 0 at
   14 distinct probes). `data/capability-probes.json` pre-registers 18 probe tasks
   from `tasks.json` with exact `pinned_command` values and an empty run list; each
   merged probe receipt counts once by probe ID and requires matching task/command
   plus matching `receipt_sha256`. The generator applies the shared factor to proof,
   service, thanks, and chores; roster is excluded because it is non-scoring.
3. **Non-financial contribution recognition ranking pool** — the four scored boards
   are summed into `ranking_pool` by actor with `by_board` components, base totals,
   and current effective totals. It remains derived-only and non-financial:
   `financial_instrument=false`, `transferable=false`, `exchangeable=false`.
4. **Self-checking generator** — `tools/five_board_recognition.py --selftest` runs a
   fixture covering epoch 0, one fast solve (all scored boards halve), slow solve and
   duplicate probe (no extra decay), two fast probes (all scored boards zero, roster
   still non-scoring), stale output failure, and mismatched command failure.
   `--check` recomputes all boards and the markdown from source files and fails on
   drift. It is appended to the existing non-scoring roster CI step.
5. **Governance scope** — all new five-board source, ledger, generated data, and
   generator paths are added to `GOVERNANCE_PATHS`.

## 2. D-table — boundaries and self-application

| id | boundary of this amendment |
|---|---|
| D1 | No row bytes, settlement leaderboard values, progress-board values, profile values, or historical credit change; the affected-rows manifest rehashes all 468 rows for auditability. |
| D2 | Non-financial boundary remains: no coin, equity, transferable balance, price, reserve, redemption, or founder allocation; forbidden financial keys/flags are rejected by `validate_output`. |
| D3 | Base points are read from existing sources or documented evidence ledgers; effective points are derived only by the shared capability factor and floor-to-centipoint rule. |
| D4 | The decay trigger is machine-checkable only from pre-registered probe IDs with matching task/command and receipt hash; no self-reported prose or duplicate solve can advance the epoch. |
| D5 | The layer is derived-only and does not edit `data/leaderboard.json`, `data/progress-board.json`, or any original settlement ledger. |
| D6 | Any future change to the five-board policy, ledgers, probes, generator, or generated outputs requires the same three-piece governance bundle. |

## 3. Enforcement status

- Generated view: `FIVE-BOARD-RECOGNITION.md` (Status: ACTIVE, 2026-12-31).
- Machine-readable output: `data/five-board-recognition.json`
  (`aml-five-board-recognition/v1`).
- Generator/checker: `tools/five_board_recognition.py` (`--write`, `--check`,
  `--selftest`).
- CI: `.github/workflows/backend-gate.yml`, existing non-scoring roster step.
- Governance receipt: this document.

## 4. Affected rows

No row bytes change. The affected-rows manifest rehashes all 468 rows:
`docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-2026-12-31-affected-rows.json`.

## 5. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "FIVE-BOARD-RECOGNITION-2026-12-31",
  "parent_commit": "f131788a43c7bad1b1a48f6af410071107fdb9d4",
  "changed_governance_paths": [
    "FIVE-BOARD-RECOGNITION.md",
    "docs/CONTRIBUTION-RECOGNITION.md",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "data/five-board-recognition.json",
    "data/capability-decay.json",
    "data/capability-probes.json",
    "data/service-ledger.json",
    "data/thanks-ledger.json",
    "tools/five_board_recognition.py",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
