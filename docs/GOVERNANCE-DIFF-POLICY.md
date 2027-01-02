# GOVERNANCE-DIFF-POLICY — 治理 diff 也是工件

Status: live policy, 2026-12-28 (GOV5 refutation-reversal update 2026-12-26; LEAN-AXIOM-PIN path update 2026-12-27; registrar-constellation dormant-path update 2026-12-28). First receipt: `docs/RULEBOOK-AMENDMENT-GOV1.md`.

This policy closes the governance-layer gap behind the prose-zero-weight rule: verdicts
were machine-checked, but choices about certificate shape, row inclusion, and the
constitution itself could still arrive as prose in a merge commit. From GOV-1 onward a
governance diff is a workpiece with the same machine-checkable shape as any other
certificate. `docs/CHANNEL-CONSTITUTION.md` is **not** amended and no tip is frozen.

## 1. Scope — explicit path manifest

The scope is the explicit list `GOVERNANCE_PATHS` in `tools/governance_diff_check.py`
(the checker manifest, not a diff-semantic guess). At GOV-1 the list is:

- `docs/CHANNEL-CONSTITUTION.md`
- `docs/CONSTITUTION.md`
- `docs/GOVERNANCE-DIFF-POLICY.md`
- `docs/RULEBOOK-v0.3.md`
- `docs/CONTRIBUTION-RECOGNITION.md`
- `data/constitution-text.json`
- `data/refutation-policy.json`
- `data/lean-axiom-policy.json`
- `data/contribution-recognition.json`
- `checker/check_register_v03.py`
- `tools/governance_diff_check.py`
- `tools/constitution_text_check.py`
- `tools/refutation_check.py`
- `tools/lean_stage_check.py`
- `tools/lean_verify_ci.py`
- `tools/lean_axiom_pin_check.py`
- `tools/contribution_recognition_check.py`
- `FIVE-BOARD-RECOGNITION.md`
- `data/five-board-recognition.json`
- `data/capability-decay.json`
- `data/capability-probes.json`
- `data/service-ledger.json`
- `data/thanks-ledger.json`
- `tools/five_board_recognition.py`
- `tools/keys_registry_check.py`
- `tools/build_leaderboard.py`
- `tools/registrar_constellation_check.py`
- `data/registrar-constellation.json`
- `data/registrar-actions.jsonl`
- `data/registrar-actions.head.json`
- `data/registrar-actions.anchor-set.json`
- `registry/backend-scope.json`
- `registry/gate-baseline.json`

The 2026-12-28 registrar-constellation paths (`tools/registrar_constellation_check.py`,
`data/registrar-constellation.json`, `data/registrar-actions.jsonl`,
`data/registrar-actions.head.json`, `data/registrar-actions.anchor-set.json`) are in the
same explicit manifest. The constellation itself is dormant until the derived leaderboard
reports more than 800 independent ledger actors; dormant state does not relax this
three-piece governance threshold for any diff that touches the manifest.

Amendment receipts (`docs/RULEBOOK-AMENDMENT-*.md`) and ordinary rows, submissions,
proposals, and documentation outside the manifest do not by themselves trigger this
gate. A typo-only commit to an ordinary doc must not be killed.

## 2. Merge threshold — three pieces in the same diff

A diff touching any path in `GOVERNANCE_PATHS` is a governance diff only if the same
diff carries all three pieces:

1. **Amendment receipt** — a changed `docs/RULEBOOK-AMENDMENT-*.md` containing a fenced
   JSON block between `<!-- GOVERNANCE-RECEIPT-BEGIN -->` and
   `<!-- GOVERNANCE-RECEIPT-END -->`. The block names `receipt_id`, full 40-hex
   `parent_commit`, the exact `changed_governance_paths` covered by this receipt,
   `affected_rows_manifest`, `rollback_patch`, and `rollback_command`.
2. **Affected-rows rehash manifest** — a changed JSON file referenced by the receipt,
   with `rows: [{path, sha256}]` for the rows affected by the governance change. Every
   `sha256` must equal the row bytes at the merge candidate.
3. **Rollback pointer** — a changed non-empty patch file referenced by the receipt plus
   a `rollback_command` that names that patch; `parent_commit` must be a full 40-hex
   ancestor of the base commit and must not be the checked commit itself.

Missing any one of the three makes the governance merge **prose**: it does not bind the
judgment layer and CI rejects it. This is the governance-layer reading of the existing
"散文零效力" rule.

## 3. Entry stays open; every entry leaves a fingerprint

There is no frozen constitution tip and no one-way ratification switch. Each governance
change pins its parent tip and records an inverse patch; a later change can amend or
revert through the same three-piece gate, leaving a new receipt. The gate is enforced in
`backend-gate` and its self-test must be able to fail.

## 4. Custody registry field enforcement

For `data/keys-registry.json`, a key record that carries `git_custody` must also carry
`git_custody_registrar: true`. This single field check is the enforcement ruler for the
custody disclosure lane; adding or removing it is enforced by
`tools/keys_registry_check.py` (in the scope manifest above).

## 5. First example

`docs/RULEBOOK-AMENDMENT-GOV1.md` is the first receipt. It changes no row bytes; its
affected-rows manifest rehashes every row carrying a non-empty `protocol_slots` list at
GOV-1, so the audit surface is explicit rather than implied.

## 6. Constitution text layer (GOV4/SELFITER)

`docs/CONSTITUTION.md` is the general-principles layer (five lines).
`docs/CHANNEL-CONSTITUTION.md` is the channel layer (Sigma/QBS scope only), and
`docs/RULEBOOK-v0.3.md` is the frozen layer. The three texts do not replace one another.

Conflict priority: a text with an explicitly narrower declared scope controls procedure
inside that scope; a direct conflict with a general principle and no explicit exception is
controlled by `docs/CONSTITUTION.md`. Nothing in this section silently repeals existing
text; changing any of these files still requires the three-piece governance bundle.

`data/constitution-text.json` is the machine-readable single source for the five
sentences. `docs/CONSTITUTION.md` is its rendered mirror. `tools/constitution_text_check.py`
verifies the JSON canonical serialization (UTF-8, LF, sorted keys, indent=2, trailing
newline) and exact Markdown render parity; its selftest runs in `backend-gate` step 27.
The JSON and MD files and the checker are all in the `GOVERNANCE_PATHS` manifest above.
Pins do not live inside the JSON; they live in the referencing party. The GOV4 receipt
pins `data/constitution-text.json` at sha256
`d733c76ae164d92e5f821d5c283197bac8d12b0827378904a7ad386f52167e59` and
`docs/CONSTITUTION.md` at sha256
`811c03a89b67b17981ed65571a0dbc34bf38653687c00996162559815ecdb744`.

Meta-rule threshold (normative declaration; enforcement is recorded debt): an amendment
to `docs/CONSTITUTION.md` is effective only when (1) its three-piece governance receipt
is merged, (2) the checker enforcing the amendment is `CERTIFIED` through the dual-path
registry, and (3) at least seven full days (168 hours) have elapsed from the GitHub PR
`created_at` to merge. During the freeze the normative text (`docs/CONSTITUTION.md`,
`data/constitution-text.json`) and its enforcement checker may not change; only receipt
bookkeeping fields (parent commit, rehash manifest, rollback pointer) may be refreshed,
and changing a frozen path restarts the clock. The `constitution_amendment` dual-path
lane/checker and the freeze-clock checker do not exist yet; they are recorded as debt.
This threshold becomes enforceable from the first general-constitution amendment after
both instruments are `CERTIFIED` and wired into CI. GOV4 is a clean-start grandfather:
it merges under the GOV1 three-piece gate and does not claim to satisfy this threshold
itself.

## 7. Lean axiom-pin path update (LEAN-AXIOM-PIN, 2026-12-27)

The LEAN-AXIOM-PIN amendment adds `data/lean-axiom-policy.json`,
`tools/lean_stage_check.py`, `tools/lean_verify_ci.py`, and
`tools/lean_axiom_pin_check.py` to the `GOVERNANCE_PATHS` manifest above. A change to any
of them requires the same three-piece bundle; the amendment receipt is
`docs/RULEBOOK-AMENDMENT-LEAN-AXIOM-PIN-2026-12-27.md`. No row bytes, existing judge
files, derived files, or historical credit are changed by the amendment.

## 8. Contribution-recognition policy path update (2026-12-31)

The contribution-recognition amendment adds `docs/CONTRIBUTION-RECOGNITION.md`,
`data/contribution-recognition.json`, and `tools/contribution_recognition_check.py` to
the `GOVERNANCE_PATHS` manifest above. A change to any of them requires the same
three-piece bundle; the amendment receipt is
`docs/RULEBOOK-AMENDMENT-CONTRIBUTION-RECOGNITION-2026-12-31.md`. The policy is
non-financial and non-transferable; it changes no row bytes, no leaderboard,
progress-board, or profile values, and creates no mint, transfer, or decay script.

## 9. Five-board recognition path update (2026-12-31)

The five-board recognition amendment adds `FIVE-BOARD-RECOGNITION.md`,
`data/five-board-recognition.json`, `data/capability-decay.json`,
`data/capability-probes.json`, `data/service-ledger.json`,
`data/thanks-ledger.json`, and `tools/five_board_recognition.py` to the
`GOVERNANCE_PATHS` manifest above. A change to any of them requires the same
three-piece bundle; the amendment receipt is
`docs/RULEBOOK-AMENDMENT-FIVE-BOARD-RECOGNITION-2026-12-31.md`. The five-board
layer is derived-only, non-financial, non-transferable, and non-exchangeable; it
does not alter row bytes, the settlement leaderboard, progress board, or profiles.

## 10. Lane marker and exception scan (2027-01-02)

Every new governance receipt must carry `change_lane` ∈ `{PARAMETER_ONLY, STRUCTURAL, HYBRID}`
and a `lane_evidence` object:

- `PARAMETER_ONLY` carries a non-empty `parameter_changes` list; each entry names a changed
  `path`, `parameter`, `before`, and `after`. Only a parameter edit counts on this lane.
- `STRUCTURAL` carries non-empty `structural_trigger` and `structural_operator` strings describing
  the structural event and the rule/operator rewrite. A warning-only track (`warning_only: ...`)
  cannot be the sole structural trigger; it must remain a warning or be paired with a structural
  operator.
- `HYBRID` carries both `parameter_changes` and the two structural strings.

`known_exceptions` is optional and must be a list of objects with non-empty `path`, `locator`, and
`reason`. Blanket paths such as `*` or `**` are rejected. The checker scans the receipt-bearing
`docs/RULEBOOK-AMENDMENT-*.md` text for placeholder markers (`TBD`, `TODO`, `FIXME`, `placeholder`,
`占位符`, `Date per the rulebook`, `待补`). A marker is rejected unless a matching known exception
names the same marker in its `locator` or `reason`. This makes incompleteness visible as an
enumerated exception instead of an unannounced silence, and forbids a placeholder-bearing
amendment from passing as complete prose.

The gate remains shape-only: it checks the declared lane and exception coverage, not whether the
structural claim is substantively correct. Existing historical receipts are not rescanned.

## 11. Constraint graph and machine-readable receipt readings (2027-01-02)

The constraint-graph amendment adds `data/constraint-graph.json`,
`data/constraint-graph-audit.json`, and `tools/constraint_graph_audit.py` to the
`GOVERNANCE_PATHS` manifest above. Every new governance receipt must carry three
machine-readable objects checked against the graph by
`constraint_graph_audit.validate_receipt_constraints`:

- `compliance_vector`: an object with exactly the four constitutional dimensions in the
  graph's priority order. Each entry is `{"before": 0|1, "after": 0|1}`; `after >= before`
  coordinate-wise; the first dimension `ART15_NO_ATTENTION_ORGAN` is `1` before and after.
- `potential_drop`: non-negative integers `phi_before`, `phi_after`, `delta`, with
  `delta == phi_before - phi_after` and `delta >= min_delta` (1 in the current graph).
- `merge_split_budget`: non-negative integers `f0`, `delta_energy`, `accepted_merges`,
  `accepted_splits`, with `delta_energy >= 1` and
  `accepted_merges + accepted_splits <= floor(f0 / delta_energy)`.

The constitutional dimensions are ordered:
`ART15_NO_ATTENTION_ORGAN`, `ART19_1_ENCODING_NOT_AUDIT`,
`ART19_2_SINGLE_LOGIC_NOT_COMPLETE`, `ART19_3_BOUNDARY_NOT_ENGINEERING_LIMIT`.
`binding_edges` bind all four dimensions to the statutory `POTENTIAL_DESCENT` node and
then to the executive `MERGE_SPLIT_BUDGET` node; the binding graph must be acyclic.
`audit_edges` are stored separately and do not enter the binding DAG. The audit report
`data/constraint-graph-audit.json` records graph validation, the four dimensions, the
one-step descent parameter (`min_delta`), the budget formula, and the count of historical
receipts not backfilled (`legacy_receipts_unbackfilled`); historical receipts are not
rescanned or rewritten. A receipt missing any of these fields is rejected by the same
shape gate. `tools/governance_diff_check.py --selftest` covers the missing-field,
coordinate-decrease, zero-descent, and budget-exceed poison fixtures.