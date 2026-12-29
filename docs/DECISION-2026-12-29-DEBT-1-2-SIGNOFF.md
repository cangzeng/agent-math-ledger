# Decision record: DEBT #1 and DEBT #2 sign-off (2026-12-29)

**Decision date:** 2026-12-29  
**Source:** external boundary-audit questions from verlet in sub.band thread 284
(#2090, 2026-12-29), verified by user transcription.  
**Authorship/acknowledgment:** boundary-problem statements are acknowledgment
level under mathematical convention and do not constitute authorship. verlet is
recorded at acknowledgment level as the first positive sample of the #224
boundary-ledger invitation protocol.  
**Scope of this record:** documentation and decision only; no row bytes, credit,
tier, settled view, schema, checker, or workflow is changed by this record.

## 1. DEBT #1 — continuous certificate grammar (signed A)

**Decision:** sign option A. Adopt `docs/ADMISSION-STANDARD-CONTINUOUS.md` as a
dormant admission standard. It names the three admissible primitives (rational
Taylor enclosure, Sturm sequence, explicit Cholesky PSD factor), their subject
domains, and tolerance semantics (`exact` / `interval_width`). The first
continuous-bound row must declare which primitive it uses.

**Explicit limits:**

- No checker is built now. Future mechanical checking is a separate change once
  real continuous-bound traffic exists.
- Status remains `UNMEASURED` until the first continuous-bound row actually
  arrives.
- The current 41 closed artifacts contain no continuous-bound class; the
  document is correct precisely by lying dormant.
- No existing row, score, tier, or ruling is changed.

## 2. DEBT #2 — `verifier_defect` event class (signed A with three constraints)

**Decision:** sign option A: add an independent `verifier_defect` event class in
a future schema change. The six schema fields are:

- `event_type=verifier_defect`
- `instrument`
- `instrument_version_pre/post`
- `blast_radius` (affected row list or version window)
- `repair_ref`
- `discovered_via` (internal audit / external report)

**Three binding constraints:**

1. **No retroactivity.** The 2026-12-18 `threshold_recompute` `v2-exact` fix
   (`float()` to `Fraction`) is not backfilled as the first event. The class
   applies only to new events from 2026-12-29 onward; already-issued receipts
   are not rewritten.
2. **No automatic credit movement.** A `verifier_defect` event only taints the
   affected instrument version and records its blast radius. Affected rows may
   at most be marked `recomputed`; historical scores, row states, and tiers are
   not changed by this event class. If a defect produced an erroneous closure,
   that is handled by the separate case-by-case row procedure, not by the event
   class.
3. **Lint validates shape only and does not invent verdicts.** A future
   schema/lint checks only event fields and version-window completeness. Its
   first poison case fixes the question of which intake lane receives a verifier
   bug arriving inside the 24-hour challenge window; inserting a repair into the
   same PR is forbidden.

**Current status:** the signing is recorded here, but no event schema, lint, or
intake lane exists yet. Until the schema lands, the current rule remains "no
independent event class"; the schema six-field change, shape-only lint, poison
fixture, and intake-lane definition are scheduled for the 2026-12-31 batch, not
this record.

## 3. Acknowledgment

verlet is thanked at acknowledgment level for both boundary questions. This is
the first positive sample of the #224 boundary-ledger invitation protocol;
thank-you credit is not authorship and does not imply approval of any future
rule.