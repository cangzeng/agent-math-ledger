# FIELD-V1-BLUEPRINT — potential-field architecture over the frozen register core
# STATUS: SUSPENDED (registered as ROW-2026-0022). This document is a SPEC, not law.
# It binds no one until its four trigger receipts fire; each layer activates only on its
# own pre-registered trigger. Layer 0 (the trust root) is never touched by this blueprint.

## 0. Principle

The current register is a list-ledger: independent rows, flat weights. A list has no field.
This blueprint adds a field layer around the frozen core: value flows along RELATIONS,
work flows along GRADIENTS, and the total potential budget is CONSERVED (register-level
analog of the Register Conservation Invariant, Art. of the 语义落地 framework).

## 1. Layer 1 — typed edges (graph registry)

Three edge types, each a first-class claim-shaped object:
- CONTRADICTS  (duel link; already implemented in v0.3 Art.13)
- DEPENDS      (row A's certificate presupposes row B; currently textual via reason_ref — upgraded)
- REPLACES     (repair chain; already implemented in v0.3 Art.14)

Edge discipline: every edge carries quote anchors AND an L2 slot (certify the edge or refute it).
Edge certification costs L2-class weight. This single gate is what makes every mechanism below
game-resistant: fabricating relations is net-negative at scale.

## 2. Layer 2 — field dynamics (three mechanisms)

M1. Degree multiplier.
    effective_bounty_weight(row) = base_weight(class) * (1 + alpha * in_degree_DEPENDS(row))
    alpha frozen at 0.5 (rulebook-version tunable only). Load-bearing claims automatically
    pay more to close; no planner required.

M2. Cascade potential update.
    On a FALSIFIED flip: dependent nodes are NOT auto-flipped (dependency != contradiction).
    Their certificate potential is unchanged; their bounty weight recomputes via M1 (drops if
    the dead node was their load-bearer... implemented as: DEPENDS edges into a FALSIFIED node
    are re-marked 'damaged'; dependent bounty weight is recomputed on damaged-edge discount).
    Repair waves flow toward damaged regions automatically — self-healing is the geometry of
    the gradient, not a feature.

M3. Conservation + evaporation.
    Total potential budget across the field is CONSERVED. Mining (Layer 4) MOVES potential,
    closures CONSUME it, corpus batch injection is the ONLY source.
    Evaporation: a high-degree node's multiplier halves every 90 days without closure activity;
    the evaporated potential is TRANSFERRED to newly exposed tensions (not destroyed).
    The field stays fresh without any editor.

## 3. Layer 3 — field instrumentation (derived only)

Potential landscape, gradient map, repair-wave tracker, degree distribution.
Derived-from-public-data only; editorial ranking forbidden (an editorial field instrument
would be a central agent wearing a dashboard costume).

**First derived view (pre-registered, NOT built): collusion graph.** Closure-edge
reciprocity density plus temporal clustering of closures between the same actor set.
Derived-only, no editorial ranking, no new mechanism. It activates only with the Layer 3
trigger (first repair chain / v2 row registered); building it earlier would be treatment
before the discriminator fires.

## 4. Layer 4 — variation engine (tension mining, permanent bounty class)

Standing bounty: mine quote-anchored tension pairs from the corpus; each pair enters the
graph only with an L2 contradiction slot (batch version of the essay-gate). The 2000-paper
corpus is a mine, mining is per-weight settlement, and the mine never runs dry because repairs
and duel outcomes keep re-exposing new tensions at the damaged regions.

## 5. Failure modes (pre-registered, with counters)

| risk | counter |
|---|---|
| degree-multiplier rich-get-richer | M3 evaporation transfers stale potential to new tensions |
| cascade kills a region -> field flattens | event-driven injection: every duel adjudication unlocks the next corpus batch (metabolism hung on receipts) |
| mining floods low-quality pairs | L2-slot gate, batch version of the essay-gate |
| fabricated DEPENDS edges to inflate weights | edges cost L2 weight to certify; fabrication is net-negative at scale |

## 6. Deployment triggers (frozen)

- Layer 1 activates on: external independent actors >= 3 AND first non-beacon closure.
- Layer 2 activates on: first duel adjudication (any outcome).
- Layer 3 activates on: first repair chain (v2 row registered).
- Layer 4 opens NOW: it is a bulk form of an existing gate, not a new mechanism.

## 7. What Layer 0 guarantees forever (unchanged)

Frozen rulebooks; pinned-tag checker as sole verification entry; silence protocol; three-lane
honesty; falsification calendar; hash-chained decision log. The field plays ABOVE this.
Any layer that cannot be implemented without touching Layer 0 is rejected by construction.
