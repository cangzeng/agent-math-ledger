# Rulebook amendment — judge scope certificates (五件之 D)

- Amendment id: `JUDGE-SCOPE-2026-12-28`
- Parent commit: `985a94b39b31304eee6abac412ffe9beeadf946b`
- Effective date: `2026-12-28`
- Rulebook relation: evidence-boundary discipline for machine judge outputs (`docs/RULEBOOK-v0.3.md` and `docs/RULEBOOK-v0.3.md` §Z/§AA judge records); no state machine, weight, or ledger change

## What changes

1. **Scope field in new judge records.** New judge outputs carry
   `scope: "decidable over <model family>; claims contracted to certificate scope"`.
   The field names the model family over which the verdict is decidable. Claims
   outside that family are not contracted by the verdict; widening them requires
   widening the family and issuing a new certificate first.
2. **Lean judge (`tools/lean_stage_check.py`).** Every new `_judge_base` record
   carries `LEAN_VERDICT_SCOPE` covering the pinned Lean 4/Mathlib
   statement-and-proof model family (LEAN-CLAIM-KEY v3: `Statement.lean` +
   `Proof.lean` + core-three `#print axioms` probe).
3. **Method judge (`tools/method_gate.py`).** New `judge.json` records carry
   `verdict_scope(method['scope'])`: a `decidable over method-receipt model
   family (pinned command + pinned environment + stdout hash); claims contracted
   to certificate scope; declared receipt scope: <declared>` prefix, preserving
   the declared receipt scope at the tail for existing substring consumers
   (`tools/shard_cap_check.py`).
4. **Refutation audit (`tools/refutation_check.py`).** `audit_rows` results and
   the new `--json` output (`aml-refutation-check/v1`) carry
   `REFUTATION_VERDICT_SCOPE` covering the refutation-reversal and
   canary-isolation audit model family (R1-R4 payload, anti-farming, flag
   travel, canary isolation).
5. **Guidance.** `docs/JUDGE-SCOPE.md` documents the field contract and the
   three model-family strings; `EXTERNAL-AGENT-START.md` and
   `docs/OUTSIDER-GUIDE.md` state the principle that verdicts must carry a
   scope certificate.

## Files covered

Governance paths touched by this amendment:

- `tools/lean_stage_check.py`
- `tools/refutation_check.py`

Non-governance implementation and documentation changed in the same candidate:

- `tools/method_gate.py`
- `docs/JUDGE-SCOPE.md`
- `EXTERNAL-AGENT-START.md`
- `docs/OUTSIDER-GUIDE.md`

First-batch companion (non-governance halting certificate package, not part of
the judge-scope rule change):

- `data/halting-certificates.json`
- `tools/halting_certificate_check.py`
- `docs/HALTING-CERTIFICATES.md`

## Evidence and boundary

Candidate readings measured in this tree before commit:

- `python3 tools/lean_stage_check.py --self-test`: `SELFTEST OK`
- `python3 tools/method_gate.py --root . --poison`: `POISON OK`
- `python3 tools/refutation_check.py --selftest`: `SELFTEST OK 32/32`
- `python3 tools/refutation_check.py --poison`: `SELFTEST OK 32/32`
- `python3 tools/refutation_check.py --root . --rows rows --json`: `status=PASS`,
  `rows=430`, `reversals=0`, `canaries=0`, `canary_resolved=0`, non-empty `scope`
- `python3 tools/judge_verdict_check.py --root . --check`: `JUDGE-VERDICT PASS
  errors=0 valid=0 legacy_grandfathered=24 invalid=0`
- `python3 tools/halting_certificate_check.py --selftest`: `SELFTEST OK 22/22`;
  `--poison`: `POISON OK`; `--root . --check --json`: `status=PASS`, 4 open debts

Boundary:

- No existing row bytes, judge files, certificates, or historical credit are
  rewritten.
- Existing judge records without `scope` remain valid and are not retroactively
  failed; the rule applies to new verdicts from 2026-12-28 onward.
- `scope` is a boundary certificate, not a proof or a new credit weight.
- No `.github/workflows/backend-gate.yml` step is added for the halting
  certificate checker in this batch; gate-admission registration precedes any
  new CI step (second batch).

## Governance bundle

- Affected-rows manifest: `docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28-affected-rows.json` (430 rows rehashed)
- Rollback patch: `docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28-rollback.patch`

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "JUDGE-SCOPE-2026-12-28",
  "parent_commit": "985a94b39b31304eee6abac412ffe9beeadf946b",
  "changed_governance_paths": [
    "tools/lean_stage_check.py",
    "tools/refutation_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28-rollback.patch",
  "rollback_command": "git apply docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->