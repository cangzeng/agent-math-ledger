# RULEBOOK-v0.3 — amendment (v0.2 的记账修正条款不受影响；本版生效日 = tag+7天，同 Art.5 延迟纪律)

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
