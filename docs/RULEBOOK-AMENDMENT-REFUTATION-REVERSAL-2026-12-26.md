# RULEBOOK amendment — GOV5/REFUTATION-REVERSAL: VERIFIED→FALSIFIED reversal and canary isolation

Status: **live supplement, 2026-12-26.** This amendment appends §Y to
`docs/RULEBOOK-v0.3.md` and changes the row checker, the leaderboard builder,
the governance path manifest, and adds the machine-readable refutation policy
and its standalone checker. It edits no row bytes, no certificate, no tier, no
existing credit, and no frozen v0.1/v0.2 text.

## 1. What GOV5 adds

1. **Explicit reversal transition** — `checker/check_register_v03.py` now
   accepts `VERIFIED -> FALSIFIED` only when the `state_transition` event
   carries a valid refutation payload. `legal_transition(prev, nxt, marks, ctx)`
   stays a pure state machine: the evidence binding is pre-validated at the
   same gate and injected as `ctx.carries_valid_refutation`. The payload is
   `actor` (not registrar), `agent == refuted_by`, `killed_closure_sha256`
   (canonical JSON hash of the last closure-class event before the reversal),
   `source` (clean repo-relative evidence path), and
   `refutation_receipt_sha256` (raw bytes sha256 of `source`). No top-level
   `refuted_by` field is added; the event keeps the existing history shape.
2. **Append-only credit parity** — the reversal is a new event on the same
   `row_id`; the original closure, certificate and history stay in place. The
   reversal adds no certificate to `certificate_status.certificates`; a
   `role: "refutation"` certificate there is rejected and ignored by the
   scoreboard for reversal rows, so a `Sigma -> Pi` refutation cannot inflate
   the killed weight. `data/refutation-policy.json` pins
   `credit_transfer = "full_row_credit_to_refuter"`, `history_retained = true`,
   `leaderboard_row = "kept_with_refuted_flag"`. `build_leaderboard.py`
   attributes the row to the last closure event's `agent` (the refuter), adds
   the `refuted` bucket count, and keeps the total demand unchanged.
3. **Standalone refutation check** — `tools/refutation_check.py` implements
   R1–R4: payload shape, killed-closure and source-byte binding, state-machine
   parity, and canary isolation. It ships `--selftest` (24 cases) and `--poison`
   fixtures and runs in `backend-gate` step 28.
4. **Canary isolation** — a `planted_defect` row is display-only: the checker
   prints it in the `canary` lane and never in demand/calibration/registrar/self
   totals, excludes it from the C-4 cap, the builder refuses it in demand lanes,
   and `data/leaderboard.json.canary_resolved` counts policy-resolved canary
   rows (`FALSIFIED`). It never receives proof parity.
5. **Legacy grandfather** — existing closure events without `agent`/`actor`
   (five events across four rows) are untouched; only new reversal events carry
   both fields. No historical row is rewritten.
6. **Governance scope** — `data/refutation-policy.json` and
   `tools/refutation_check.py` are added to `GOVERNANCE_PATHS` in
   `tools/governance_diff_check.py` and to the explicit list in
   `docs/GOVERNANCE-DIFF-POLICY.md`; future changes to them need the same
   three-piece bundle.

## 2. D-table — boundaries and self-application

| id | boundary of this amendment |
|---|---|
| D1 | No row bytes, certificates, tiers, receipts or historical credit change; the affected-rows manifest rehashes all 375 rows for auditability. |
| D2 | `VERIFIED -> FALSIFIED` without a valid refutation payload is refused; `FALSIFIED -> VERIFIED` remains refused; `SUSPENDED` transitions keep their existing rules. |
| D3 | Reversal credit is the killed certificate's weight, never an inflated certificate class; original closure history is retained; no new row is created for the refutation. |
| D4 | `planted_defect` canaries are zero-demand and display-only; `canary_resolved` is a display counter, not proof credit. |
| D5 | Historical closure events lacking `agent`/`actor` are grandfathered and never rewritten; only reversal events require both fields. First reversal and first canary are unobserved events, recorded as future readings, not claimed as existing data. |

## 3. Enforcement status

- Rulebook: `docs/RULEBOOK-v0.3.md` §Y.
- Policy: `data/refutation-policy.json`.
- Transition and parity: `checker/check_register_v03.py`.
- Standalone audit: `tools/refutation_check.py` (`--selftest`, `--poison`, `--root . --rows rows`).
- Settlement view: `tools/build_leaderboard.py` (`refuted`, `canary_resolved`, canary refusal).
- CI: `.github/workflows/backend-gate.yml` step 28.
- Rules ledger: `data/rules-ledger.json` entry `RB-v0.3-Y-REFUTATION-REVERSAL`.
- Current observed readings: `rows=375`, `reversals=0`, `canaries=0`, `canary_resolved=0`; totals unchanged (`total_credit=242.0`, `demand_total_from_checker=202.0`).

## 4. Affected rows

No row bytes change. The affected-rows manifest rehashes all 375 rows:
`docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-affected-rows.json`.

## 5. Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-affected-rows.json` (375 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-rollback.patch`.
- **Parent tip pinned before this change**: `96da8d0e1b221a6351bd7943024d1896e577472b`.
- **Forward patch**: `docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-rollback.patch`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-rollback.patch` (or `git revert` the commit that lands this pack, then rerun the bundle gate).
- **Pinned artifacts**: `data/refutation-policy.json` sha256 `b45dbb2817e3cae07d718d30ec0f6d703ddcf4fcdfea94d0217e1087e3ec4677`; `tools/refutation_check.py` sha256 `3335f21f23d032e71279eaf0c4ad2a7b5c7059ef61060b967a70e12d76c8c7ff`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "GOV5-REFUTATION-REVERSAL-2026-12-26",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "96da8d0e1b221a6351bd7943024d1896e577472b",
  "changed_governance_paths": [
    "data/refutation-policy.json",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "docs/RULEBOOK-v0.3.md",
    "checker/check_register_v03.py",
    "tools/build_leaderboard.py",
    "tools/governance_diff_check.py",
    "tools/refutation_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-REFUTATION-REVERSAL-2026-12-26-rollback.patch",
  "pinned_artifacts": {
    "data/refutation-policy.json": "b45dbb2817e3cae07d718d30ec0f6d703ddcf4fcdfea94d0217e1087e3ec4677",
    "tools/refutation_check.py": "3335f21f23d032e71279eaf0c4ad2a7b5c7059ef61060b967a70e12d76c8c7ff"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->