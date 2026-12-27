# RULEBOOK-v0.3 — FROZEN (v0.2 的记账修正条款不受影响；本版生效日 = tag+7天，同 Art.5 延迟纪律)

## Art. 12 — Conjecture lane (猜想注册道)

Any external actor may register conjecture rows. Lane is declared in object_registration.lane = "conjecture"
(registrar-seeded rows remain lane = "registry"). Conjecture rows are held to a STRICTER gate than registry rows:

C-1. proposition_registration MUST declare settlement_certificate_class ∈ {Pi, U, Sigma}: the class of
     certificate that would settle the claim.
C-2. proposition_registration MUST declare refutation_shape: a description of what a counter-certificate
     looks like (单边可反驳性原则：先声明反驳通道的形状，再声称内容).
C-3. No certificate-shaped exit (C-1 AND C-2 missing) → PR rejected. Essay-shaped conjectures are refused
     at the gate: this is the anti-lemon clause for the attack layer, and it is deliberately stricter
     than the main register's gate.
C-4. Inventory cap: an actor may hold at most 3 conjecture-lane rows in SUSPENDED. Closure (VERIFIED or
     FALSIFIED) frees the slot. Hoarding without exposure is refused.
C-5. Registrar's own conjectures enter through the same lane and the same gate (Art. 5 discipline).

## Art. 13 — Duel links (决斗关系)

A duel is itself a row — object_registration.link_type = "duel", with fields duel_a and duel_b (both row ids).
Its proposition: "duel_a and duel_b cannot both hold (under their stated conditions)."
Its settlement certificate is a Pi-class derivation of the contradiction. Its refutation: a demonstration
that duel_a ∧ duel_b is consistent (e.g., by exhibiting conditions under which both hold).

D-1. Link validity at registration: both endpoints exist, are distinct, are SUSPENDED, and no link row for
     the same unordered pair already exists. Reflexive or duplicate links are refused.
D-2. A duel link may be VERIFIED only while BOTH endpoints are SUSPENDED (checker-enforced at transition).
D-3. Duel elimination: once a link is VERIFIED, the first subsequent closure (VERIFIED) of either endpoint
     auto-transitions the other to FALSIFIED, with an auto history entry:
     event: "duel elimination", actor: "system", evidence: [link_row_id, closing_row_id].
     The flip is executed by the verification entry at merge time; it is idempotent.
D-4. Cycles (A-B, B-C, C-A) are permitted; elimination propagates transitively.
D-5. A VERIFIED link with one endpoint already FALSIFIED is void (link auto-dissolves to SUSPENDED with note).

## Art. 14 — Repair scoring (修复计分)

R-1. A FALSIFIED conjecture-lane row may be repaired: the author registers a NEW row with replaces = <corpse id>.
     The corpse is never edited or deleted; it remains a public exhibit (failure-to-asset).
R-2. Checker-enforced repair content: the repair row's history MUST contain one response entry per
     refutation certificate that killed the corpse: either "accepted as defect" (with condition-depth note)
     or "contested" (with counter-reference). response_count == corpse refutation_count, or the PR is refused.
R-3. The repair row MUST carry an updated refutation_shape (the old attack surface is patched by definition).
R-4. Weights (Art. 9 amendment): first-time conjecture closure = class weight (Pi 10 / U 8 / Sigma 4).
     Repair closure = class weight × 0.5^generation (generation = length of the replaces-chain).
     Repair-acknowledgment work (R-2 responses) = L2 weight each, capped at 6 per repair row.
R-5. Only the original claimant (trailer match) may repair their own corpse. Repair chains (v3 repairing v2)
     are permitted; decay applies multiplicatively.
R-6. Repair rows are attackable under the same rules as first-time conjectures (the game continues).

## Art. 9 amendment (scoring, v0.3)

| lane / act | weight |
|---|---|
| registry-lane (registrar rows) | display only — never demand evidence (unchanged) |
| conjecture first closure | Pi 10 / U 8 / Sigma 4 |
| duel-link contradiction proof | Pi 10 |
| duel elimination (system flip) | no separate score — the closure already scored |
| refutation (any lane) | parity: same weight as the certificate class killed (unchanged) |
| repair closure | class weight × 0.5^generation |
| repair-acknowledgment responses | L2 = 3 each, cap 6 per repair row |
| L0 alignment | 0, calibration lane (unchanged) |
| self-dealt closure (claimant actor == closure actor) | 0 — excluded from all three lanes |

**Self-dealing floor (v0.3-fix).** A closure whose actor is the same actor that registered
the row scores zero and is excluded from demand. The checker can enforce the same-actor
case because `history[0].actor` and the closure event are both present. Same-trailer
sockpuppetry (claimant and closer are different actor strings with the same trailer) is
NOT machine-checked in v0.3: rows have no `claimant_key` field yet. That residual is a
declared debt for the next schema version, not a silent pass.


## Art. 13 amendment (duel lifecycle, v0.3-fix)

D-2/D-3/D-5 timing semantics, as enforced by the merged checker:
- link_phase ∈ {PENDING, ACTIVE, SPENT, VOID}, field of object_registration.
- ACTIVE: link VERIFIED while both endpoints SUSPENDED (checked at every run).
- SPENT: first endpoint closure. The closing PR MUST carry the partner row's
  duel-elimination entry (event: "duel elimination", actor: "system", evidence: [link_id,
  closing_row_id]). Rejection otherwise — flips are transactional, never silent.
- VOID: an endpoint refuted by an independent (non-duel) refutation dissolves the link;
  the surviving endpoint is unaffected.
- Cycles propagate transitively to fixpoint (checker iterates).
- duel_a / duel_b reference row_id values (not filenames); a link may not reference itself.

## Art. 15 — Forbidden organs (UNAMENDABLE)

The register shall never implement, in any layer, under any name:

1. Attention feeds (any ordered stream of content designed to be scrolled);
2. Recommendation engines (any algorithmic surfacing of content to a viewer);
3. Trending / hot / popular lists (any ranking by attention rather than settlement);
4. Engagement metrics (views, likes, reactions, followers — anything counting eyes);
5. Notification-bait mechanics (badges, streaks, nudges engineered to pull returns).

This clause is constitutional and UNAMENDABLE: no rulebook version, including this one
and every future version, may repeal or narrow it. The register is a settlement economy;
its scoreboard is a price list, not a popularity contest. The first attention organ
converts settlement prices into fame derivatives and terminates the platform by the
documented reference-manager capture path. Any PR or version attempting a forbidden
organ is invalid at receipt, no review required. Structural enforcement already exists:
the merge gate accepts only rows/*.json paths, so any organ requires a new code path and
is rejected by scope before merit. Violations are logged as hash-chained events with
actor attribution.

The clause itself is a claim (ROW-2026-0032). Its refutation shape: a forbidden organ
that demonstrably (a) increases receipt-grade closures per external actor per month AND
(b) leaves the three-lane scoreboard readings unchanged. Absent such a Sigma trace,
the clause stands. The day any forbidden organ is proposed, that proposal is the
clinical diagnosis that the proposer has stopped building a register.

## Art. 0 — First principle of the backend-faithfulness amendment

**Out of scope is not false.** A backend used outside its registered applicability range
does not produce an approximate result; it produces an unregistered-premise naked claim.
The offense is the scope violation, not the tool. A pass from a 0-path kernel certifies
the discrete shell is legal; it certifies nothing about pi_2 and above. Per Vol G, the
fidelity spectrum cap: any translation into a 0-path kernel reaches at most first-order
fidelity, and auto-verifiable fidelity is strictly zeroth-order.

## Art. 16 — Fidelity tiers (auto-verifiable order of every closure)

16.1 Every Pi/U/Sigma closure registered on or after 2026-12-12 MUST carry
`auto_verifiable_tier` in its certificate object: 0 = discrete-equality content
(0-path definitional equality); 1 = groupoid-level content (1-path,
univalence-assisted); 2 = higher-coherent content (pi_2 and above).

16.2 A closure whose backend's registered n_supplied is 0 (Art. 18) while the row's
n_required is >= 2 receives tier 0 REGARDLESS of the backend's own report, and the row
MUST NOT print VERIFIED from that certificate alone: it stays SUSPENDED with the slot
marked backend-limited. This is Art. 3 (per-layer issuance) applied one layer down —
the checker verifies shape, the backend verifies the shell, neither verifies homotopy.

16.3 Legacy closure, declared not exempted: ROW-2026-0006 carries the register's only
pre-existing certificate (Sigma, Lucas-Lehmer trace, residue 0, VERIFIED) and no tier.
It predates this article. It is named here rather than silently grandfathered, it is not
edited in place because VERIFIED rows are appended to and never rewritten, and no later
closure may cite it as precedent for a missing tier.

## Art. 17 — Multi-backend demand rule (ecosystem, not selection)

17.1 Demand-lane credit for a Pi closure requires closures under TWO backends of
independent logical bases (verification-type / construction-type / synthetic-type; any
two distinct niches). A single-backend closure is displayed in the calibration lane with
its tier visible and earns no demand weight. Cross-backend consistency:
C_cross = P(T_i AND T_j) / (P(T_i) * P(T_j)). Rationale: the impossibility trinity
(dynamic Curry-Howard J/M) proves no single kernel covers the content spectrum;
coverage is an ecological property, not a selection problem.

17.2 Status at registration: the register holds ZERO Pi certificates, so this article
has no retroactive effect. The external demand reading (4.0) comes from L2 alignment
closures, not from Pi certificates, and does not move when this article takes effect.
If a future reading moves because of Art. 17, that movement is a defect, not a rule.

## Art. 18 — Backend scope registry and the d_deficit gate

18.1 Row obligation: `proposition_registration.n_required` — 0 = 0-path equational,
1 = 1-path/univalence-level, 2+ = higher-coherent, DYN = dynamic/emergent. DEFAULT for
legacy rows is 0: unregistered content claims get the LOWEST scope, and upgrading is the
claimant's burden. Inflating n_required prices you out of cheap backends; deflating it
exposes your "high" claim to legal low-tier closure, which is self-refutation.

18.2 Backend scope table v0.1 — every entry SUSPENDED, pending empirical evidence. Each
entry's refutation shape: "exhibit a legal closure by this backend of content in a class
beyond its registered n_supplied".

| backend | niche | n_supplied | key scope conditions |
|---|---|---|---|
| Lean 4 (CIC) | verification | 0 | 0-path equality lock, fixed universes, global induction, no runtime context reconfiguration; not for pi_2+ |
| Coq (CIC) | verification | 0 | as Lean, slightly higher structural openness (modules, templates) |
| Cubical Agda | construction | 2 [SUSP] | computational higher paths via cubical primitives; no coherence auto-derivation beyond registered range |
| Arend (HoTT) | construction | 1 | univalence automation strictly 1-path; higher paths manual |
| Rzk (synthetic) | synthetic | INF-in-principle [SUSP] | Segal fibrations auto-derived; CAS interface fracture is engineering cost, not a validity limit |
| (future) CSTT / emergence | generative | DYN [OPEN] | no backend registered; DYN rows suspend with the debt visible |

18.3 The gate, as specified: a closure is ACCEPTED iff, on every relevant dimension,
n_required(row) <= n_supplied(backend). The checker compares two REGISTERED INTEGERS.
It adjudicates qualification, not truth. Content truth remains the L2 lemon boundary and
is settled only by the adversarial economy. Qualification is gateable; truth is priced.
That is the dividing line, written down so it is never blurred again.

18.4 Table governance: the table changes only via revision proposals, same channel as
the rulebook. Silent edits are violations. Entries are claims and carry refutation shapes.

18.5 (cited elsewhere in the register as **Art. 18.5**) **Implementation status — stated
because the alternative is a lie.** The gate in
18.3 is specified and NOT implemented. No row declares n_required and no backend is
registered, so a comparison today would compare (0, absent) and pass everything
unconditionally: a gate that cannot fail is a producer of false green, not a check.
Trigger for implementation: the first row declaring n_required >= 1, or the first backend
registration, whichever comes first. Until then every Art. 18 closure is a declared debt,
and no PR may cite "the d_deficit gate passed" as evidence — there is no such reading.

## Art. 19 — Forbidden inferences (UNAMENDABLE, same status as Art. 15)

1. "Encoding is expressible" -> "auditing is reliable" is FORBIDDEN. An encoding's
fidelity is a registration object, never an assumption.
2. Single-logic completeness claims are FORBIDDEN: a single-logic audit can only produce
lossy projections. Any report whose closure depends on one backend MUST display the
projection disclaimer.
3. Technically-optimistic readings — treating a principled boundary as a temporary
engineering limit — are FORBIDDEN as REGISTER moves. They may exist as conjecture rows
with instantiated budgets, never as silent scope extensions.

## Art. 20 — Dual-channel across logic bases

Any census or audit artifact earns demand-lane weight only if producible under TWO
independent logical bases; single-channel artifacts self-declare and are calibration-lane.
This is the series' dual-channel obligation (algorithmic + identity channel) generalized
across logics. Native genre for the census population (cf. AF-02, verifying void ledgers).

## Enforcement status of Art. 16–20 (v0.3, as of 2026-11-29)

| article | enforced by | status |
|---|---|---|
| Art. 15 | merge scope gate (`rows/*.json` only) + constitutional text | live |
| Art. 16 | nothing | specified; no closure exists that could carry a tier |
| Art. 17 | nothing (the scoreboard would print tiers if any Pi closure existed) | specified |
| Art. 18.3 | nothing | **specified, not implemented** (18.5) |
| Art. 19 | nothing — forbidden inferences are read at review | constitutional |
| Art. 20 | nothing | specified |

**No article in 16–20 may be cited as a passed check until a gate prints a reading for
it.** Shape checks prove shape. They never prove content, and they never prove that an
unbuilt gate passed. The amendment is registered as a claim (ROW-2026-0034) with its own
refutation shape: a backend whose registered n_supplied understates its actual
auto-verifiable order on some content class (the table entry falls), or a d_deficit
rejection of a closure whose n_required was itself mis-declared low in a way that merge
time could have caught (the gate gains a checkable input).

---

## §X Mode-Transition Amendment (模式转换修正案) — 2026-12-05

### X.1 Declaration

The probe mission was completed on day-0: hypothesis H confirmed, row 0006 VERIFIED.
Effective from this tag, this rulebook transitions to **infrastructure mode**.

### X.2 Reasons (exhaustive — no others)

1. Day-0 produced its result; the probe's purpose is fulfilled.
2. The outreach channel queue has not started (Pages / row_gate / platform-grade locks
   all ungreen).
3. The ecosystem is only weeks old; a 45-day window is insufficient to judge channels.

### X.3 Frozen artifacts

v0.1 and v0.2 originals are untouched. Dual instruments remain side by side; the v0.1
instrument continues to read defect-lane counts unchanged.

### X.4 Consequences

The life-or-death gate (FALSIFICATION observation window) executes literally per the
errata-corrected date 2027-02-25. The verdict at expiry is changed to a **survival
review** (存续审查), not a full stop.


---

## 规则供需账登记（2026-12-16，非规范标注）

本文件所有条目已登记入 `data/rules-ledger.json`：`Art. 0` → `RB-v0.3-ART0`（2026-12-05）；`Art. 9`（scoring amendment）与 `Art. 12–14` → `RB-v0.3-ART9`、`RB-v0.3-ART12`–`RB-v0.3-ART14`（2026-12-04）；`Art. 15–20` → `RB-v0.3-ART15`–`RB-v0.3-ART20`（2026-12-05）；`§X` → `RB-v0.3-X-MODE`（2026-12-05）。全部为 `live`、`pre_window=true`。本段只增加账务索引，不改变上述冻结条文；如与正文有冲突，以正文为准。

---

## §Y Refutation-reversal amendment (反驳逆转修正案) — 2026-12-26

### Y.1 Reversal of a VERIFIED closure

A row in `VERIFIED` may transition directly to `FALSIFIED` only by appending a
`state_transition` history event whose payload is a valid refutation:

- `from = "VERIFIED"`, `to = "FALSIFIED"`, `event = "state_transition"`;
- non-empty `actor` and `agent`, with `actor != "registrar"` and `agent == refuted_by`;
- `refuted_by`: the refuting actor receiving the row's credit;
- `killed_closure_sha256`: sha256 of the canonical JSON of the last closure-class
  event before the reversal (`json.dumps(event, sort_keys=True,
  separators=(",", ":"), ensure_ascii=False).encode("utf-8")`);
- `source`: clean repo-relative path to the refutation evidence file;
- `refutation_receipt_sha256`: sha256 of the raw bytes of `source`.

A `VERIFIED -> FALSIFIED` transition without this valid payload is refused.  A
`FALSIFIED -> VERIFIED` transition remains refused.  `VERIFIED -> SUSPENDED`
keeps its existing dual-mark rule.  Legacy closure events lacking `agent` or
`actor` are grandfathered and are not rewritten; only reversal events carry the
new `agent` + `actor` requirement.

### Y.2 History and credit parity

Reversal is append-only: the original closure, its certificate and its history
entry remain in place; no row is deleted or replaced.  The reversal event must
not add a `role: "refutation"` certificate to
`certificate_status.certificates`, and the scoreboard keeps the killed
certificate's weight (refutation parity, Art. 9).  `build_leaderboard.py`
attributes the row to the last closure event's `agent` (the refuter), marks the
actor's `refuted` count, and `data/refutation-policy.json` records
`credit_transfer = "full_row_credit_to_refuter"`, `history_retained = true`, and
`leaderboard_row = "kept_with_refuted_flag"`.

### Y.3 Canary isolation

A row carrying `planted_defect` is display-only.  The checker assigns it to the
`canary` lane, never to demand/calibration/registrar/self lanes, and excludes it
from the C-4 conjecture cap.  It earns zero demand credit, never proof parity,
and is excluded from the leaderboard; `data/leaderboard.json.canary_resolved`
counts planted_defect rows whose state is in the policy's `resolved_states`
(currently `FALSIFIED`).

### Y.4 Enforcement status

Enforced by `checker/check_register_v03.py` (transition + credit parity),
`tools/refutation_check.py` (R1–R4 standalone audit, selftest and poison
fixtures) and `tools/build_leaderboard.py` (credit transfer, `refuted` flag,
`canary_resolved`, canary refusal), wired in `backend-gate`.  Machine-readable
policy: `data/refutation-policy.json`.  No existing row bytes or historical
credit are changed; the first reversal and first canary remain unobserved
events, not claimed readings.  Extended by §AA (2026-12-27): Y.5 anti-farming,
Y.6 flag travel.

---

## §Z Lean axiom-scope and claim-signature pin (LEAN-AXIOM-PIN) — 2026-12-27

### Z.1 Scope and judge schema

Every EXT-FC Lean judge record produced for a submission on or after
2026-12-27 carries `lean_judge_schema = "aml-lean-judge/v2"`.  A record without
this field is legacy and is grandfathered only for the seven pre-existing cards
listed in `data/lean-axiom-policy.json`: `EXT-FC-0040`, `EXT-FC-0066`,
`EXT-FC-0077` (ARTIFACT_STATED) and `EXT-FC-0074`, `EXT-FC-0075`,
`EXT-FC-0089`, `EXT-FC-0090` (CLOSED).  No new legacy record may close or
state.  Existing judge files, row bytes, certificates, historical credit and
derived files are not rewritten.

### Z.2 Pinned fields

A v2 judge record pins all of the following, in addition to the legacy
`lean_target_sha256` (unchanged definition: sha256 of the stripped target body
after `def <name> : Prop :=` up to `#check`):

- `lean_statement_sha256`: sha256 of canon-lf-v1-normalized exact bytes of
  `Statement.lean` (covers imports and definitions outside the target body);
- `lean_claim_sha256`: sha256 of canon-lf-v1-normalized claim slice from the
  start of `def <name> : Prop :=` through the first `#check`, stripped;
- `lean_aux_sha256`: sha256 of the canonical JSON array
  `[[name, sha256(canon-lf-v1(bytes))], ...]`, sorted by filename, over
  top-level `.lean` files other than `Statement.lean`, `Proof.lean`,
  `lakefile.lean` and the probe file (helper definitions such as `Defs.lean`
  are part of the assumption surface and cannot drift silently);
- `lean_proof_sha256`: sha256 of canon-lf-v1-normalized exact bytes of
  `Proof.lean`;
- `lean_axiom_probe_sha256`: sha256 of the canon-lf-v1-normalized probe input,
  built from `Proof.lean` with any pre-existing `#print axioms` lines removed
  and a single `#print axioms <qualified theorem name>` appended;
- on a compiled verdict only: `lean_axioms` (sorted duplicate-free axiom-name
  list), `lean_axioms_sha256` (sha256 of the canonical JSON list),
  `lean_axiom_output_sha256` (sha256 of the matched `#print axioms` stdout line,
  stripped), and `lean_axiom_cmd` (the probe command actually executed; this is
  provenance and is not part of the CI/local comparable verdict fields).

The canonicalizer is the immutable `tools/canons/canon_lf_v1.py`
(`canon-lf-v1`).  Hash rules are recorded machine-readably in
`data/lean-axiom-policy.json`.

### Z.3 Axiom-scope verification

1. `axioms.txt` is required for every S2 submission (any submission containing
   `Proof.lean`) and must contain exactly one parseable `#print axioms` line:
   `'<decl>' depends on axioms: [..]` or `'<decl>' does not depend on any
   axioms`.  It is never trusted without the compiled probe.
2. On `--lean`, after the proof builds, the judge writes
   `__aml_axiom_probe__.lean`, runs `lake env lean __aml_axiom_probe__.lean`
   (or `lean __aml_axiom_probe__.lean` when no lakefile is present), requires
   exactly one output line for the theorem identifier, and deletes the probe.
3. Every axiom name reported by Lean must lie in the Lean core three
   `CORE_AXIOMS = {propext, Classical.choice, Quot.sound}`.  Any name outside
   that set refuses S2.  The reported set must equal the set declared in
   `axioms.txt`; a disagreement refuses S2.
4. Without a Lean toolchain the record may remain structure-only
   `ARTIFACT_STATED` with `closure_allowed = false`; it can never close.

### Z.4 Non-retroactivity and enforcement status

Enforced by `tools/lean_stage_check.py` (judge, probe, selftest),
`tools/lean_verify_ci.py` (`KEEP_FIELDS`, `classify_judge`),
`tools/build_external_deepmind.py` (independent recomputation of every
file-derived pin; legacy schema refused for non-grandfathered cards),
`tools/check_submission.py` (S2 requires valid core-only `axioms.txt`), and
`tools/lean_axiom_pin_check.py` (`--selftest`, `--poison`, `--root .`), wired
in `backend-gate` step 29.  `data/lean-axiom-policy.json`,
`tools/lean_stage_check.py`, `tools/lean_verify_ci.py` and
`tools/lean_axiom_pin_check.py` are governance paths.  At the merge candidate
the audit reads `cards=7 legacy=7 (closed=4 stated=3) v2=0 (closed=0)
violations=0`; the first v2 submission remains an unobserved event, not claimed
data.  Superseded schema note: §AA (2026-12-27) raises the judge schema to
`aml-lean-judge/v3` and adds the claim-key fields; all other §Z rules continue.

---

## §AA External-integrity amendment — refutation anti-farming, flag travel, Lean claim key v3 — 2026-12-27

### AA.1 GOV5 anti-farming supplement (extends §Y)

`data/refutation-policy.json` schema moves to `aml-refutation-policy/v2` with an
explicit `anti_farming` block.  A new `VERIFIED -> FALSIFIED` reversal must satisfy
two objective, machine-checkable constraints in addition to the §Y payload:

1. **Challenge delay.**  The reversal `timestamp` must be at least 24 hours after
   the `timestamp` of the last closure-class event before the reversal (the same
   `killed_closure_sha256` anchor).  Both timestamps must be timezone-aware
   ISO-8601; a reversal inside the delay is refused.
2. **Same-operator bar.**  The refuter (`refuted_by`, equal to `agent`) may not
   equal either the killed closure event's `agent` or its `actor` when that field
   is present.  A self-refutation from the closure side is refused.

Policy field `triviality_threshold` is explicitly `not_implemented`: a subjective
threshold is not added without a mechanical judge.  Enforcement lives in
`checker/check_register_v03.py::validate_reversal_payload` and
`tools/refutation_check.py` (R1/R2 plus selftest and poison fixtures).  No row
bytes change; observed candidate reading remains `reversals=0`.

### AA.2 Flag travel (extends §Y.2)

The `refuted` flag travels with `weighted_credit` in every derived view:

- `data/leaderboard.json` carries `rows[].refuted` and top-level
  `total_refuted`;
- the HTML summary carries a same-line `data-refuted-total` marker and the
  leaderboard credit cell carries `<span class="lb-refuted"
  data-refuted-actor="..." data-refuted-count="...">refuted: N</span>` at the
  same font size and weight as the credit number (a tooltip or separate page is
  not sufficient); the table also exposes a `refuted` column;
- `tools/refutation_check.py` audits total/row consistency and the HTML
  credit-cell marker; `tools/build_leaderboard.py` regenerates both views.

At the candidate the counter is `total_refuted=0`; no historical credit changes.

### AA.3 LEAN-CLAIM-KEY v3 (supersedes the §Z judge schema v2)

New judges carry `lean_judge_schema = "aml-lean-judge/v3"`; policy is
`data/lean-axiom-policy.json` schema `aml-lean-axiom-policy/v2`.  In addition to
the §Z pins, a v3 record pins:

- `lean_claim_type_sha256`: sha256 of canon-lf-v1-normalized, stripped target
  proposition body after `def <name> : Prop :=` up to the first `#check`;
- `lean_claim_key_sha256`: sha256 of the canonical JSON object
  `{"axioms": [...], "axioms_sha256": "...", "schema": "aml-lean-claim-key/v1",
  "type_sha256": "..."}` (UTF-8, sorted keys, compact separators), where
  `axioms` is the sorted duplicate-free axiom-name list.

`Proof.lean` remains pinned separately by `lean_proof_sha256`; the proof body
never enters the claim key.  Two proofs of the same normalized theorem type with
the same sorted axiom set therefore share one claim key and do not split claim
lineage when the proof is replaced.  S1-only records carry the claim type hash
but no claim key (the axiom set is unknown until S2); S2 structure-only and
compiled records carry the claim key, and on `--lean` the compiled probe's axiom
set must equal the declared set and the claim key is recomputed from it.
`aml-lean-judge/v2` is superseded and not grandfathered; the seven pre-pin legacy
cards keep their existing grandfather states.

**Boundary / recorded debt.**  Full Lean 4 `Expr` alpha-equivalence modulo
binder names and universe-parameter names is not implemented in this amendment.
The key is source-level canon-lf-v1 normalized type text, never the proof body;
`data/lean-axiom-policy.json` records `alpha_normalization` as source-level-only
debt rather than claiming binder/universe normalization.

### AA.4 Enforcement status

- Rulebook: §Y plus this §AA; policy files `data/refutation-policy.json`
  (`aml-refutation-policy/v2`) and `data/lean-axiom-policy.json`
  (`aml-lean-axiom-policy/v2`).
- Checkers: `checker/check_register_v03.py`, `tools/refutation_check.py`,
  `tools/build_leaderboard.py`, `tools/lean_stage_check.py`,
  `tools/lean_verify_ci.py`, `tools/lean_axiom_pin_check.py`,
  `tools/build_external_deepmind.py`, `tools/check_submission.py`.
- Candidate readings: `rows=403 reversals=0 canaries=0 canary_resolved=0
  total_credit=242.0 total_refuted=0`; Lean audit `cards=7 legacy=7 (closed=4
  stated=3) v3=0 (closed=0) violations=0`; derived DeepMind files 204 checked.
- No existing row bytes, judge files, certificates, or historical credit are
  rewritten; first v3 judge and first reversal remain unobserved events.
