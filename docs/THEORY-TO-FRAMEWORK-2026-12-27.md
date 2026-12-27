# Theory-to-framework delivery (2026-12-27)

This note records the seven-line application package and the corrections made before
landing. All paths are relative to the repository root; every number below is copied from
the machine-read files or produced by the listed commands.

## B — Gate-correlation audit (declared matrix)

- Declaration: `data/gate-correlation.json`; derived report: `data/gate-reliability.json`; tool: `tools/gate_correlation_audit.py`.
- Scope: **declared subset, n=15 gate-check units**, not the workflow-step count. The workflow has **55 named steps** at this commit (reported separately as `workflow_named_steps_total`).
- Families (declared, not measured): `hash-canon` 3 checks ρ=0.6; `registry-keys` 3 checks ρ=0.5; 9 checks independent (off-diagonal 0).
- Formula: `ρ̄ = mean off-diagonal correlation`; `n_eff = n / (1 + (n-1)ρ̄)`. For a single block the hard bound `1/ρ` is recorded per family.
- Reading: `ρ̄=0.031429`, **`n_eff=10.4167`**, inflation **1.440×**. Sensitivity at ρ±0.1: `n_eff` range **9.8684–11.0294** (span 1.1610).
- **`q=UNMEASURED`, `v=UNMEASURED`** (not zero). They stay UNMEASURED until labeled poison counts are supplied; the report always prints q, v, ρ source and n_eff together, never a single scalar alone.
- The earlier headline `8.55` came from a tool outside the diff; its matrix could not be reproduced, so it is not carried forward. This declaration replaces it.

## D — Two-ledger separation

- Rulebook amendment: `docs/RULEBOOK-AMENDMENT-THEORY-TO-FRAMEWORK-2026-12-27.md` §D; ledger entry `RB-v0.3-AB-TWO-LEDGER-SEPARATION`; `docs/RULEBOOK-v0.3.md` bytes unchanged (FROZEN).
- Guard: `tools/build_leaderboard.py::two_ledger_error` runs in `refresh` / `--check`; `--poison` proves merging `t2_credit` into `weighted_credit` or relabeling a table header into `closure` is rejected.
- Existing output remains unchanged: `total_closure_credit=290.0` (`weighted_credit` 242.0 + cross 48.0), `t2_credit_total=204.0`, `work_credit_total=250.0`, `total_score=744.0` (actual values at this commit; `--check` reads the live ledgers).
- Three-piece governance bundle: affected-rows manifest (all rows rehashed, no row bytes changed) and rollback patch accompanying the amendment receipt.

## F — Dual-timestamp theoretic anchor corrected

- Correct formula/value in `docs/OUTSIDER-GUIDE.md` case 4: `P(identity|w)=exp(-λw)`; at `λ=0.1/day`, `w=50 days`, `P=exp(-5)=6.737947×10^-3` (**0.674%**).
- Label: construction example, not a measured retention rate. The earlier `4.5×10^-5` value corresponds to `λw≈10` and is not used.

## C — Residual census

- `data/external-rejections.json`: every one of the 5 records gained manual `residual_class`, `address`, and `classification_basis`; original `reason` text is untouched.
- Classification: `coverage_gap/object=2` (#11, #36); `implementation_drift/object=3` (#44, #45, #49); all other 3×3 cells = 0. #49 also notes a medium-side derived-view drift secondary note; its primary blocker is the object's syntax/unresolved identifier.
- `tools/residual_census.py` validates the 3×3 schema, rejects missing/unclassified/forbidden "network" wording, and derives `data/residual-census.json`.

## A — Judge-verdict v4 tri-state

- Policy: `data/judge-verdict-policy.json` (`aml-judge-verdict/v4`: `PASS` / `FAIL` / `UNDETERMINED`; account→cost-bearer map fixed in `tools/judge_verdict_v4.py`).
- `UNDETERMINED` must carry `(account, cost_bearer, next_action)`; accounts are `missing_certificate`→`submitter`, `missing_data`→`acquisition_channel`, `unresolved_conflict`→`independent_arbiter`, `unowned_cost`→`candidate_rejected`.
- Wiring: `tools/lean_stage_check.py` attaches v4 fields on every fresh judge and `tools/lean_verify_ci.py` validates them when present; `tools/method_gate.py` attaches `PASS` on success and a classified failure verdict on refusal; `tools/pre_gate_ci.py` adds `verdict_tri`/`undetermined` while keeping the legacy `verdict` field.
- Grandfather clause: 23 existing judge records without `judge_verdict_schema` are counted as `legacy_grandfathered`, not failed or rewritten. New records carrying the field must validate (`tools/judge_verdict_check.py --root . --check`).
- q/v splitter: `judge_verdict_v4.measure_q_v` reports false-accept q and false-reject v separately; zero denominator returns `UNMEASURED`.

## E — Premise-consumption receipts

- `tools/vacuity_check.py --consumption --receipt <file>` validates `aml-consumption-receipt/v1`: non-empty declared `inputs` (`id`, `kind`, `value`, optional `sha256`) and non-empty `derivation`; every input token (value or sha256) must appear in the derivation payload or the receipt is `VACUOUS (consumption)`.
- `--consumption --root .` scans only v1 receipts; legacy receipts are not retroactively scanned (`CONSUMPTION SKIP` when none exist). The existing vacuity step in `backend-gate.yml` now runs selftest, `-O` selftest, and root scan.

## G — Ordinal depth

- `docs/METHOD-RECEIPTS.md` adds the ordinal-depth paragraph: finite n → depth n; ω is the supremum of finite depths (not a single infinite-depth item); ω+1 follows; ω·2 is two ω blocks; depth is an ordinal `<ω1`, not “∞”, and no fixed layer threshold is an automatic fail rule.

## Verification snapshot (local)

```
python3 tools/gate_correlation_audit.py --selftest      # 6/6 OK
python3 tools/gate_correlation_audit.py --root . --check # GATE-RELIABILITY OK
python3 tools/gate_correlation_audit.py --root . --poison # 7/7 OK
python3 tools/residual_census.py --selftest             # 6/6 OK
python3 tools/residual_census.py --root . --check        # RESIDUAL-CENSUS OK
python3 tools/residual_census.py --root . --poison       # 5/5 OK
python3 tools/judge_verdict_check.py --selftest          # 10/10 OK
python3 tools/judge_verdict_check.py --root . --check    # PASS, legacy_grandfathered=23
python3 tools/judge_verdict_check.py --root . --poison   # 6/6 OK
python3 tools/vacuity_check.py --self-test               # PASS
python3 tools/vacuity_check.py --consumption --root .    # SKIP (no v1 receipts yet)
python3 tools/lean_stage_check.py --self-test            # SELFTEST OK
python3 tools/pre_gate_ci.py --selftest                  # SELFTEST OK
python3 tools/method_gate.py --root . --poison           # POISON OK
python3 tools/method_gate_ci.py --selftest               # SELFTEST OK
python3 tools/build_leaderboard.py --rulebook-tag ... --check  # CHECK PASS
python3 tools/build_leaderboard.py --rulebook-tag ... --poison # POISON PASS
python3 tools/rules_lint.py --root .                     # PASS errors=0
```
