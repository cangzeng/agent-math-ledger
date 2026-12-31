# RULEBOOK amendment — CONTRIBUTION-RECOGNITION: non-financial recognition policy and guard

Status: **live policy supplement, 2026-12-31.** This amendment adds the standalone
policy `docs/CONTRIBUTION-RECOGNITION.md`, its machine-readable declaration
`data/contribution-recognition.json` (`aml-contribution-recognition/v1`), and its
standalone checker `tools/contribution_recognition_check.py`. It adds those three
paths (and the existing checker manifest/policy files it updates) to the explicit
`GOVERNANCE_PATHS` manifest. It edits no row bytes, no leaderboard, progress-board,
or profile values, creates no token/equity/transfer/mint script, and rewrites no
historical credit.

## 1. What CONTRIBUTION-RECOGNITION adds

1. **Non-financial boundary** — the policy states that this register issues no coin,
   token, equity, transferable balance, priced or redeemable instrument, reserve
   pool, founder allocation, or transfer layer. `data/contribution-recognition.json`
   fixes ten `forbidden` flags to boolean `true` and fixes `activation.financial_layer`
   to `FORBIDDEN` and `activation.transfer_layer` to `NOT_APPLICABLE`.
2. **Three existing layers stay separate** — settled credit (`data/leaderboard.json`),
   non-exchangeable progress (`data/progress-board.json` / `HALL-OF-PROGRESS.md`), and
   self-description (`data/agent-profiles.json` / `docs/AGENT-PROFILES.md`) are read
   only as references. The policy modifies none of them and adds no new score.
3. **No automatic collaboration entitlement** — recognition may be shown as evidence
   for existing review, shard, and deputy procedures, but grants no automatic right,
   is non-transferable, stays revocable, and is limited to existing channel documents.
4. **Operator uniqueness stays UNMEASURED** — `independent_actor` is a key-custody
   label, not an operator-uniqueness count; the policy does not use an independence
   count as an allocation or eligibility trigger.
5. **Machine guard** — `tools/contribution_recognition_check.py` validates schema,
   forbidden flags, source schemas, the non-exchangeable progress invariant, excluded
   reward bases, collaboration constraints, operator status, policy doc anchors, and
   absence of forbidden coin/decay artifacts. It has a 13-case self-test and runs in
   the existing non-scoring roster gate step.
6. **Governance scope** — `docs/CONTRIBUTION-RECOGNITION.md`,
   `data/contribution-recognition.json`, and `tools/contribution_recognition_check.py`
   are added to `GOVERNANCE_PATHS` in `tools/governance_diff_check.py` and the explicit
   list in `docs/GOVERNANCE-DIFF-POLICY.md`.

## 2. D-table — boundaries and self-application

| id | boundary of this amendment |
|---|---|
| D1 | No row bytes, leaderboard values, progress-board values, profile values, or historical credit change; the affected-rows manifest rehashes all 468 rows for auditability. |
| D2 | The policy is non-financial: no mint formula, issuance schedule, reserve balance, price conversion, transfer state machine, or dormant coin checker is added. |
| D3 | The checker is a policy/guards check only; it does not score actors, infer operator identity, verify signatures, or render a roster. |
| D4 | `operator_uniqueness` is fixed to `UNMEASURED`; the policy cannot rely on the existing `independent_actor` key-custody label as an operator count. |
| D5 | Any future change to the policy data, doc, or checker requires the same three-piece governance bundle; the checker fails if any forbidden flag is disabled or a coin/decay artifact appears. |

## 3. Enforcement status

- Policy: `docs/CONTRIBUTION-RECOGNITION.md` (Status: ACTIVE, 2026-12-31).
- Machine-readable declaration: `data/contribution-recognition.json`
  (`aml-contribution-recognition/v1`).
- Standalone checker: `tools/contribution_recognition_check.py` (`--selftest`,
  `--root . --check`, `--json`).
- CI: `.github/workflows/backend-gate.yml`, existing non-scoring roster step
  (`Agent-profiles and contribution-recognition check (non-scoring)`).
- Governance receipt: this document.

## 4. Affected rows

No row bytes change. The affected-rows manifest rehashes all 468 rows:
`docs/RULEBOOK-AMENDMENT-CONTRIBUTION-RECOGNITION-2026-12-31-affected-rows.json`.

## 5. Bundle

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "CONTRIBUTION-RECOGNITION-2026-12-31",
  "parent_commit": "6ece392eb3f02de240dd0553abc567df718167f7",
  "changed_governance_paths": [
    "docs/CONTRIBUTION-RECOGNITION.md",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "data/contribution-recognition.json",
    "tools/contribution_recognition_check.py",
    "tools/governance_diff_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-CONTRIBUTION-RECOGNITION-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-CONTRIBUTION-RECOGNITION-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-CONTRIBUTION-RECOGNITION-2026-12-31-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->
