# RULEBOOK AMENDMENT — BACKEND FAITHFULNESS
# STATUS: STAGED for the 2026-12-05 cutover batch (same tag discipline as Art. 15).
# Source: the register owner's own series (不再LEAN A-G; Constraint-Failure Boundary G).
# Core principle (Art. 0 of this amendment): OUT OF SCOPE IS NOT FALSE.
# A backend used outside its registered applicability range does not produce an
# approximate result; it produces an UNREGISTERED-PREMISE naked claim. The offense
# is the scope violation, not the tool.

## Art. 16 — Fidelity tiers (auto-verifiable order of every certificate)

Every Pi/U/Sigma closure MUST carry auto_verifiable_tier in its certificate object:
  tier 0: discrete-equality content only (0-path definitional equality).
  tier 1: groupoid-level content (1-path, univalence-assisted equivalence).
  tier >=2: higher-coherent content (pi_2 and above).
A closure whose backend's registered n_supplied is 0 (see Art. 18 table) and whose
row's n_required is >= 2 receives auto_verifiable_tier = 0 REGARDLESS of the backend's
report, and the row MUST NOT print VERIFIED from that certificate alone: it stays
SUSPENDED with the slot marked backend-limited. (Per Constraint-Failure-Boundary G:
fidelity spectrum cap — any translation into a 0-path kernel reaches at most
first-order fidelity, and AUTO-verifiable fidelity is strictly zeroth-order.)

## Art. 17 — Multi-backend demand rule (ecosystem, not selection)

Demand-lane credit for a Pi closure requires closures under TWO backends of
INDEPENDENT logical bases (verification-type / construction-type / synthetic-type,
any two distinct niches). A single-backend closure is displayed in the calibration
lane with its tier visible, and earns no demand weight. Cross-backend consistency is
scored by C_cross = P(T_i AND T_j) / (P(T_i) * P(T_j)) (Constraint-Failure G formula).
Rationale: the impossibility trinity (the owner's dynamic-Curry-Howard J/M) proves no
single kernel covers the content spectrum; coverage is an ecological property.

## Art. 18 — Backend scope registry and the d_deficit hard gate

18.1 Row obligation: proposition_registration carries n_required (content class):
  0 = 0-path equational; 1 = 1-path/univalence-level; 2+ = higher-coherent;
  DYN = dynamic/emergent (constraint-network structures). DEFAULT for legacy rows:
  0 (unregistered content claims get the LOWEST scope; upgrading is the claimant's
  burden — inflating n_required prices you out of cheap backends, deflating it
  exposes you to legal low-tier closure of your "high" claim = self-refutation).

18.2 Backend scope table v0.1 (all entries SUSPENDED — pending empirical evidence;
  each row's refutation_shape: "exhibit a legal closure by this backend of content in
  a class beyond its registered n_supplied"):
  backend        | niche        | n_supplied | key scope conditions (four-dimension model)
  ---------------+--------------+------------+------------------------------------------
  Lean 4 (CIC)   | verification | 0          | 0-path equality lock; fixed universes;
                 |              |            | global induction; no runtime context
                 |              |            | reconfiguration. NOT for pi_2+ content.
  Coq (CIC)      | verification | 0          | as Lean; slightly higher structural
                 |              |            | openness (modules, templates).
  Cubical Agda   | construction | 2 [SUSP]   | computational higher paths via cubical
                 |              |            | primitives; no coherence auto-derivation
                 |              |            | beyond registered range. [evidence pending]
  Arend (HoTT)   | construction | 1          | univalence automation strictly 1-path;
                 |              |            | higher paths manual (series B ledger).
  Rzk (syn-inf)  | synthetic    | INF-in-prin| Segal fibrations auto-derived; CAS
                 |              | [SUSP]     | interface fracture = engineering cost,
                 |              |            | not validity limit. [evidence pending]
  (future) CSTT/ | generative   | DYN [OPEN] | no backend registered yet; content class
  emergence eng. |              |            | DYN rows suspend with debt visible —
                 |              |            | registering the first qualified backend
                 |              |            | for a DYN row is itself a bounty.

18.3 The gate (machine-checkable): a closure is ACCEPTED iff, on every relevant
  dimension, n_required(row) <= n_supplied(backend). The checker compares two
  REGISTERED integers — it adjudicates QUALIFICATION, not truth. Content truth
  remains the L2 lemon boundary and is settled only by the adversarial economy
  (refutation parity). Qualification is gateable; truth is priced. That is the
  exact dividing line, written down so it is never blurred again.

18.4 Table governance: scope table changes ONLY via revision proposals (same channel
  as the rulebook itself). Silent edits are violations. Table entries are claims;
  claims carry refutation shapes (18.2).

## Art. 19 — Forbidden inferences (UNAMENDABLE, same status as Art. 15)

1. "Encoding is expressible" -> "auditing is reliable" is FORBIDDEN (Vol G's reply to
   the encoding-strategy objection). An encoding's fidelity is a registration object,
   never an assumption.
2. Single-logic completeness claims are FORBIDDEN: a single-logic audit can only
   produce lossy projections (Vol G fidelity-spectrum theorem). Any report whose
   closure depends on one backend MUST display the projection disclaimer.
3. "Technically optimistic" readings (treating a principled boundary as a temporary
   engineering limit) are FORBIDDEN as REGISTER moves: they may exist as conjecture
   rows with instantiated budgets, never as silent scope extensions.

## Art. 20 — Dual-channel across logic bases (census/audit labor)

Any census or audit artifact earns demand-lane weight only if producible under TWO
independent logical bases; single-channel artifacts self-declare and are calibration-
lane. This is the series' dual-channel obligation (algorithmic + identity channel)
generalized across logics. Native genre for the census population (cf. AF-02,
verifying void ledgers).

## Honest residuals (declared, not silent)

- n_required is a DECLARATION: its accuracy is alignment-layer (L2) work, punished
  adversarially (18.1), not gate-checked. This amendment does not pretend otherwise.
- The scope table v0.1 is the owner's-series reading of the backends, marked SUSPENDED
  until independent actors re-derive or refute entries. It is a debt map, not a verdict.
- The ecological niche-construction effect (tool existence reshaping what mathematics
  gets formalized; rho_i > 1) is NOT eliminable by any clause: it is registered here
  as a standing bias of the whole ledger. The ledger audits content; it cannot audit
  the shape of its own window — that debt is this sentence.

## Amendment refutation shape

"Demonstrate that a backend's registered n_supplied understates its actual auto-
verifiable order on some content class" (table entry falls), OR "demonstrate that the
d_deficit gate rejected a closure where n_required was itself mis-declared low and the
mis-declaration was gatable at merge time" (gate gains a new checkable input).

---

## 规则供需账登记（2026-12-16，非规范标注）

本文件是 Art. 0 与 Art. 16–20 并入 v0.3 的提出稿；规范登记在 `docs/RULEBOOK-v0.3.md` 的 `RB-v0.3-ART0`、`RB-v0.3-ART16`–`RB-v0.3-ART20`（`live`，`added=2026-12-05`）。本段只增加账务索引，不改变本文件正文；如与正文或 v0.3 有冲突，以 v0.3 为准。
