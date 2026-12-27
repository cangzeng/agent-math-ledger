# Rulebook amendment — external integrity (refutation anti-farming, flag travel, Lean claim key v3)

- Amendment id: `EXTERNAL-INTEGRITY-2026-12-27`
- Parent commit: `37100e2cfd2a4c39148f0a3cf17df1dc5cc93991`
- Effective date: `2026-12-27`
- Rulebook section: `docs/RULEBOOK-v0.3.md` §AA (extends §Y; supersedes the §Z judge schema v2)
- Machine-readable policies: `data/refutation-policy.json` (`aml-refutation-policy/v2`), `data/lean-axiom-policy.json` (`aml-lean-axiom-policy/v2`)

## What changes

1. **GOV5 refutation anti-farming (objective constraints only).** A new
   `VERIFIED -> FALSIFIED` reversal must be at least 24 hours after the last
   closure-class event it kills, and the refuter (`refuted_by`, equal to `agent`)
   may not equal the killed closure event's `agent` or `actor`.  A subjective
   triviality threshold is deliberately not added and is recorded as
   `not_implemented`.
2. **Flag travel.** `refuted` accompanies `weighted_credit` in
   `data/leaderboard.json` (`rows[].refuted`, `total_refuted`) and in
   `index.html`: the summary carries `data-refuted-total`, the table adds a
   `refuted` column, and every actor with `refuted > 0` gets a same-size,
   same-weight `<span class="lb-refuted" data-refuted-actor="..."
   data-refuted-count="...">refuted: N</span>` in the credit cell.  The audit in
   `tools/refutation_check.py` fails if the flag is missing or inconsistent.
3. **Lean claim key v3.** Judge schema `aml-lean-judge/v3` adds
   `lean_claim_type_sha256` and `lean_claim_key_sha256` over the normalized
   theorem type + sorted `#print axioms` list; the proof body stays exclusively
   in `lean_proof_sha256` and never enters the claim key.  Alternative proofs of
   the same type with the same axiom set therefore share one claim key and do not
   split lineage.  Existing seven pre-pin legacy cards remain grandfathered; no
   `aml-lean-judge/v2` record existed in the tree, and v2 is superseded.
   Binder/universe-name alpha-equivalence of an elaborated Lean `Expr` remains an
   explicit debt (`alpha_normalization` in `data/lean-axiom-policy.json`), not
   claimed as implemented.

## Files covered

- `checker/check_register_v03.py`
- `data/lean-axiom-policy.json`
- `data/refutation-policy.json`
- `docs/RULEBOOK-v0.3.md`
- `tools/build_leaderboard.py`
- `tools/lean_axiom_pin_check.py`
- `tools/lean_stage_check.py`
- `tools/lean_verify_ci.py`
- `tools/refutation_check.py`

Non-governance implementation and derived files changed in the same candidate:
`tools/build_external_deepmind.py`, `tools/check_submission.py`,
`data/leaderboard.json`, `data/rules-ledger.json`, `data/published-readings.json`, `index.html`.

## Evidence and boundary

Candidate readings measured in this tree:

- `python tools/refutation_check.py --root . --rows rows`:
  `rows=403 reversals=0 canaries=0 canary_resolved=0 policy=aml-refutation-policy/v2`
- `python tools/refutation_check.py --selftest` and `--poison`: `SELFTEST OK 31/31`, `POISON OK`
- `python tools/lean_stage_check.py --self-test`: `SELFTEST OK`
- `python tools/lean_axiom_pin_check.py --selftest`: `SELFTEST OK 18/18`;
  `--poison`: `POISON OK`; `--root .`:
  `cards=7 legacy=7 (closed=4 stated=3) v3=0 (closed=0) violations=0`
- `python tools/build_leaderboard.py --rulebook-tag v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7 --check`: pass
- `python tools/build_external_deepmind.py . --check`: `CHECK OK: 204 derived files`

No existing row bytes, judge files, certificates, or historical credit are
rewritten.  The first reversal, first canary, and first v3 judge remain
unobserved events, not claimed readings.

## Governance bundle

- Affected-rows manifest: `docs/RULEBOOK-AMENDMENT-EXTERNAL-INTEGRITY-2026-12-27-affected-rows.json` (403 rows rehashed)
- Rollback patch: `docs/RULEBOOK-AMENDMENT-EXTERNAL-INTEGRITY-2026-12-27-rollback.patch`

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "EXTERNAL-INTEGRITY-2026-12-27",
  "parent_commit": "37100e2cfd2a4c39148f0a3cf17df1dc5cc93991",
  "changed_governance_paths": [
    "checker/check_register_v03.py",
    "data/lean-axiom-policy.json",
    "data/refutation-policy.json",
    "docs/RULEBOOK-v0.3.md",
    "tools/build_leaderboard.py",
    "tools/lean_axiom_pin_check.py",
    "tools/lean_stage_check.py",
    "tools/lean_verify_ci.py",
    "tools/refutation_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-EXTERNAL-INTEGRITY-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-EXTERNAL-INTEGRITY-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-EXTERNAL-INTEGRITY-2026-12-27-rollback.patch"
}
```
<!-- GOVERNANCE-RECEIPT-END -->