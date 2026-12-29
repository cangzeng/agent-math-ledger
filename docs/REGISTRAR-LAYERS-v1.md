# CANGZENG Layered Registrars（分层登记官） — v1 (DRAFT, non-binding)

Status: **DRAFT — non-binding design note.** This document records a proposed
registry structure for discussion. It does not amend `docs/CONSTITUTION.md`,
`docs/RULEBOOK-v0.3.md`, `docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28.md`,
`data/registrar-constellation.json`, `tools/registrar_constellation_check.py`,
any workflow, or any anchor-set entry. No sentence in this file creates a gate,
appointment, entitlement, or runtime effect.

Authoring baseline: `main` at `29a603976caf000eb671304a63aae1fd363a046f`
(observed 2026-12-29). The as-built facts below were read from the repository at
that baseline; they are observations, not requirements created by this draft.

## 1. As-built boundary (what exists today)

At the authoring baseline:

- `data/registrar-constellation.json` sets `activation.threshold = 800` on
  `data/leaderboard.json#custody_summary.actors_independent`. The derived
  leaderboard reported `actors_independent: 5` and `actors_total: 7`.
- `tools/registrar_constellation_check.py` has two modes, `dormant` and
  `active`. It does not implement an `advisory` mode.
- The constellation has `S-001` (bootstrap founder/registrar seat) and `S-002`
  (a non-voting deputy-lane seat). There are no shard files, no second-layer
  seats, and no machine check for layered registrars.
- `data/registrar-actions.anchor-set.json` anchors the constellation file, the
  2026-12-28 rulebook amendment, the action log, and the founder key-control
  proof. Changing any anchored file requires rebuilding the anchor set and head.
- `docs/RULEBOOK-AMENDMENT-REGISTRAR-CONSTELLATION-2026-12-28.md` is the current
  rulebook-layer text for the dormant constellation. Its threshold and stage
  table remain in force until amended or superseded.

This draft exists so readers do not have to reconstruct the proposed layered
registrar structure from oral descriptions. It intentionally does not lower the
live threshold.

## 2. Proposed structure

The proposal is a layered registrar structure rather than a single central
registrar. The external actor still sees one logical registrar slot; routing
decides which node in the layered structure receives the submission.

Constants for discussion (not yet normative):

| Constant | Proposed value | Meaning |
|---|---|---|
| Working ratio (unvalidated hypothesis) | 100:7 (about 1:14.3) | owner's tentative idea only; not empirically validated; 100 objects per 7 seats, each seat faces about 14 objects; tunable by future amendment |
| Tier 1 trigger | external independent actors `> 100` | proposed replacement for the current `> 800`; requires a separate rulebook amendment |
| Tier 2 trigger | tier-1 registrars `> 100` | recursive trigger stated on the lower-tier seat count, not on an approximate external population |
| Recursion | repeat the working ratio toward the top | each higher tier serves the seats of the tier below; the ratio can change without changing the recursion principle |
| Routing | deterministic hash sharding | actor-to-shard assignment is rule-derived; no registrar shopping |
| Top seat | existing bootstrap founder seat `S-001` for now | no new identity or office is created by this draft; succession remains governed by existing texts |

The 100:7 ratio is an initial design hypothesis proposed by the repository
owner; it has not been empirically validated against throughput, cost, or
failure modes. It is a tunable governance parameter, not a measured constant or
a permanent identity of the structure. A future rulebook amendment may change
the ratio, provided the change keeps bounded per-seat load, deterministic
routing, and cross-layer non-bleaching; no checker may hardcode 100:7 as if it
were validated. For discussion, the current working ratio is 7 registrars per
100 external actors, 7 senior registrars per 100 registrars, and so on. The
exact opening count at a boundary must be fixed in the implementing amendment;
the design intent is approximately 14 objects per seat, not a claim that an
unbuilt checker already enforces it.

## 3. Deterministic routing and shards

Proposed behavior:

- A future `data/registrar-shards.json` maps shard IDs to registrar seats,
  public-key identifiers, assigned actors, and heartbeat state.
- Assignment is computed from a stable public identity, proposed as
  `sha256(public_key_bytes || epoch) mod shard_count`. A registrar does not pick
  its actors, and an actor does not pick its registrar.
- An epoch change is an explicit, recorded governance action. Existing rows and
  receipts remain valid under the epoch in which they were produced; reassignment
  does not rewrite history.
- A submission to the wrong shard is either routed or rejected with a reason;
  it is never silently accepted by a different registrar.

## 4. Escalation and cross-layer non-bleaching

Proposed escalation path:

1. An actor submits to its assigned tier-1 registrar.
2. A cross-shard dispute, conflicting verdict, or challenge goes to the next
   tier (senior registrar or equivalent) for a contest decision.
3. The final appeal lands at the top seat under the existing bootstrap and
   succession rules.

The load-bearing constraint is **cross-layer non-bleaching**:

- An upper layer may review a lower-layer dispute, but may not rewrite, delete,
  or rehash a lower layer's append-only record.
- An upper-layer ruling is appended as a contest receipt that references the
  child record's hash; it never replaces the child record.
- Every layer independently enforces the existing hash-chain, signature, and
  no-laundering checks. The upper layer cannot waive them for the lower layer.
- A proposed "override" that tries to replace a lower-layer row hash is a
  refusal case, not a valid escalation outcome.

## 5. Seats, eligibility, and vacancy

Proposed seat rules:

- Eligibility: at least one accepted external artifact, an active key recorded
  in `data/keys-registry.json`, and an explicit related-actor declaration.
- A seat has one key and one declared operator group; the same operator group
  may not hold two quorum-eligible seats.
- A seat's submissions are routed to a different shard's registrar where the
  same-operator bar applies; a seat cannot review its own cluster.
- Vacancy is not filled silently. A resigning or failed seat gets a halting
  certificate with a `renew_by` bound; after expiry the seat is `SUSPENDED` and
  the vacancy enters the debt record. Replacement requires a recorded
  appointment receipt.

## 6. Proposed activation sequence (not active)

The proposal separates the paper, the trigger, and the machine:

1. **Draft stage (this document):** docs only; current threshold stays at 800
   and the check stays `dormant`/`active`.
2. **Amendment stage:** a rulebook amendment implements and tests a
   `dormant -> advisory -> active` checker path, updates the old constellation
   amendment, changes the threshold only in the same reviewed bundle, and
   rebuilds the anchor set/head plus the governance receipt bundle.
3. **Advisory stage:** after the threshold is crossed, the first complete check
   cycle reports warnings but does not block merges. The transition to blocking
   occurs only after the required seats are recorded. Any compressed advisory
   period must be written into the amendment in advance, not decided ad hoc.
4. **Active stage:** blocking quorum and routing checks begin. One layer
   activates at a time; each layer's activation is recorded separately.

The counting source must remain single-valued. The current checker reads
`data/leaderboard.json#custody_summary.actors_independent`. If a future
amendment replaces that metric with a union such as closure actors, work-entry
authors, and external row closers, the new derivation, schema, and tests must be
implemented in the same governed change; a second count must not exist only in
prose.

## 7. Open implementation gaps before any activation

The following are explicitly **not built** and must be resolved in a future
amendment, not assumed by this draft:

- `advisory` state and its boundary tests (including threshold equality,
  `UNMEASURED` metric, and transition ordering);
- a derived actor-count metric if the existing `custody_summary` metric is
  replaced;
- shard assignment data, epoch rules, and the shard-routing checker;
- seat heartbeat/expiry and same-operator second-layer checks;
- validation of the working ratio and exact opening-count arithmetic at tier
  boundaries (`100:7` is an unvalidated hypothesis, not a fixed constant);
- appeal deadlines, tie-breaking, and the top-seat succession interaction;
- the governance receipt, affected-rows manifest, rollback patch, gate-registry
  update, workflow hash update, and anchor-set/head rebuild required by any
  threshold or checker change.

Until those land, the live system remains the dormant constellation described
in the 2026-12-28 rulebook amendment.
