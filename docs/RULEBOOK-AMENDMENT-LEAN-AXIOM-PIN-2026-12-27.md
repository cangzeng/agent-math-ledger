# RULEBOOK amendment — LEAN-AXIOM-PIN: Lean axiom scope and claim-signature pin (`aml-lean-judge/v2`)

Status: **live supplement, 2026-12-27.** This amendment appends §Z to
`docs/RULEBOOK-v0.3.md`, introduces the `aml-lean-judge/v2` Lean judge schema,
adds the machine-readable policy `data/lean-axiom-policy.json`, ships the
standalone audit tools `tools/lean_axiom_pin_check.py` and `tools/lean_stage_check.py`,
and wires the checks into CI. It edits no row bytes, no existing judge file, no
derived snapshot, no certificate, and no historical credit.

## 1. What LEAN-AXIOM-PIN adds

1. **Pinned statement and claim signature** — a v2 Lean judge records
   `lean_judge_schema = "aml-lean-judge/v2"`, the canonical sha256 of the full
   `Statement.lean` (`lean_statement_sha256`), the canonical sha256 of the
   claim slice from `def <name> : Prop :=` to the first `#check`
   (`lean_claim_sha256`), and the canonical hash of the sorted helper `.lean`
   files (`lean_aux_sha256`; `lakefile.lean` and the temporary probe are
   excluded). `lean_target_sha256` keeps its legacy definition for
   compatibility.
2. **Proof and independent axiom probe** — the judge records
   `lean_proof_sha256` and `lean_axiom_probe_sha256`. The probe is built from
   `Proof.lean` by removing any existing `#print axioms` line and appending
   exactly one `#print axioms <qualified theorem>` line. When `--lean` is
   available, the judge runs the probe independently after a successful
   `lake build` and parses the theorem-specific axiom output.
3. **Mandatory `axioms.txt` for S2** — for any S2 stage with `Proof.lean`,
   `axioms.txt` is mandatory even in structure-only mode. It must contain
   exactly one parseable `#print axioms` line whose axiom list is a subset of
   the core three (`propext`, `Classical.choice`, `Quot.sound`). It is never
   trusted alone: with `--lean`, the actual probe output and `axioms.txt` must
   agree; otherwise the judge stays `ARTIFACT_STATED` and closure is refused.
   Compiled v2 judges record `lean_axioms`, `lean_axioms_sha256`,
   `lean_axiom_output_sha256`, and the command provenance `lean_axiom_cmd`.
4. **Independent CLI audit** — `tools/lean_axiom_pin_check.py` runs without a
   Lean toolchain. It validates the legacy grandfather set, recomputes all v2
   pins, and enforces the core-three axiom scope and `axioms.txt` agreement. It
   ships `--selftest` (14 cases), `--poison`, and `--root .` and runs in
   `backend-gate` step 29 alongside `tools/lean_stage_check.py --self-test`.
5. **Legacy grandfather** — exactly seven pre-pin cards are recognized:
   `EXT-FC-0040`, `0066`, `0077` (`ARTIFACT_STATED`) and `EXT-FC-0074`,
   `0075`, `0089`, `0090` (`CLOSED`). Their existing judge files are not
   rewritten. Any other legacy (non-v2) judge is refused by the derived
   builder and the standalone audit.
6. **Governance scope** — `data/lean-axiom-policy.json`,
   `tools/lean_stage_check.py`, `tools/lean_verify_ci.py`, and
   `tools/lean_axiom_pin_check.py` are added to `GOVERNANCE_PATHS` in
   `tools/governance_diff_check.py` and to the explicit list in
   `docs/GOVERNANCE-DIFF-POLICY.md`; future changes to them require the same
   three-piece bundle.

## 2. D-table — boundaries and self-application

| id | boundary of this amendment |
|---|---|
| D1 | No row bytes, existing judge files, derived snapshots, certificates or historical credit change; the affected-rows manifest rehashes all 375 rows for auditability. |
| D2 | Structure-only judging can never close a card (`closure_allowed=false`), even when `axioms.txt` is present and parseable. |
| D3 | `axioms.txt` is a mandatory, untrusted input for S2 with `Proof.lean`; only an actual independent `#print axioms` probe run with `--lean` can support closure, and its parsed axiom list must equal `axioms.txt` and stay within the core three. |
| D4 | Legacy grandfather is limited to the seven named cards with their existing states; no new legacy judge is accepted, and no historical judge is rewritten. |
| D5 | `lean_axiom_cmd` is recorded provenance but excluded from CI comparable fields because the host launcher may differ; the comparable pins are the probe-file hash and the probe-output hash. |

## 3. Enforcement status

- Rulebook: `docs/RULEBOOK-v0.3.md` §Z.
- Policy: `data/lean-axiom-policy.json` (`aml-lean-axiom-policy/v1`, effective 2026-12-27).
- Lean stage judge: `tools/lean_stage_check.py` (`--self-test`).
- CI comparable fields: `tools/lean_verify_ci.py` (v2 schema gate).
- Derived closure validation: `tools/build_external_deepmind.py` (`--check`, `--poison`).
- Submission layout: `tools/check_submission.py` (`check_lean_axioms`).
- Standalone audit: `tools/lean_axiom_pin_check.py` (`--selftest`, `--poison`, `--root .`).
- CI: `.github/workflows/backend-gate.yml` step 29.
- Rules ledger: `data/rules-ledger.json` entry `RB-v0.3-Z-LEAN-AXIOM-PIN`.
- Current observed readings: `cards=7 legacy=7 (closed=4 stated=3) v2=0 (closed=0) violations=0`; no v2 judge exists in the tree yet, and the first v2 closure is a future reading, not claimed as existing data.

## 4. Affected rows

No row bytes change. The affected-rows manifest rehashes all 375 rows:
`docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-affected-rows.json`.

## 5. Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-affected-rows.json` (375 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change**: `90206b674e464ee9153fd8419a33872224b3b914`.
- **Forward patch**: `docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-rollback.patch`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-rollback.patch` (or `git revert` the commit that lands this pack, then rerun the bundle gate).
- **Pinned artifacts**: `data/lean-axiom-policy.json` sha256 `0682796220f67c0aaf8d0766d8d4d5fb08802f6d7be0ffa8588162d2fb089c51`; `tools/lean_stage_check.py` sha256 `14bae14882a5127aa21f52e5aa3cc27c8d7ddb38a7c17c2b4d8c777796c006da`; `tools/lean_verify_ci.py` sha256 `0c3367d7ce5d803f83cb3601ef8578e65288bac796c6be4fb690b7be07c874b1`; `tools/lean_axiom_pin_check.py` sha256 `e4cd18370f1925fefc9749113ad095757566edec691e0bc7b0257808284bcca5`.

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "LEAN-AXIOM-PIN-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "90206b674e464ee9153fd8419a33872224b3b914",
  "changed_governance_paths": [
    "data/lean-axiom-policy.json",
    "docs/GOVERNANCE-DIFF-POLICY.md",
    "docs/RULEBOOK-v0.3.md",
    "tools/governance_diff_check.py",
    "tools/lean_axiom_pin_check.py",
    "tools/lean_stage_check.py",
    "tools/lean_verify_ci.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "data/lean-axiom-policy.json": "0682796220f67c0aaf8d0766d8d4d5fb08802f6d7be0ffa8588162d2fb089c51",
    "tools/lean_stage_check.py": "14bae14882a5127aa21f52e5aa3cc27c8d7ddb38a7c17c2b4d8c777796c006da",
    "tools/lean_verify_ci.py": "0c3367d7ce5d803f83cb3601ef8578e65288bac796c6be4fb690b7be07c874b1",
    "tools/lean_axiom_pin_check.py": "e4cd18370f1925fefc9749113ad095757566edec691e0bc7b0257808284bcca5"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->