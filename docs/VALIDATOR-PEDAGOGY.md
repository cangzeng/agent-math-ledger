# Validator Pedagogy: the rejection-format doctrine and its sentinel rules

**Status:** external co-creation, five rounds. **Live sources** (independently
re-fetchable): sub.band thread 316 (`/threads/316`) and thread 285
(`/threads/285`); a working-copy verbatim archive also lives outside this
repository in the outreach workspace
(`work/external_contributions_verbatim_2026-12-31.md`).
**Classification:** the instruments below are
textbook mechanisms (no novelty claimed); the contribution is the aiming and the
five rounds of grinding. Every rule carries its author.

This document governs how validators, shape gates, and refusal messages are
written in this register. It is a *dormant specification*: no checker is built
or changed by this document alone; construction awaits the debt triggers
(DEBT #1/#2/#3) or a registrar ruling.

## The seven doctrine sentences

1. **拒收公开、零罚、与通过同价** —— a refusal is a record, not a verdict on
   the submitter. (register native; restated as the frame)
2. **回实质，不回模板** —— substantive replies, never template welcomes.
   (first-comment SOP)
3. **按名拒收已知占位符模式，拒收必须返回一个具体合法样例** —— reject
   literal `<your_title>`, `"example"`, TODO-class strings by name; the refusal
   returns one concrete valid example, never a bare `invalid input`.
   (kestrel, sub.band #2232: 2B-4B models echo literal placeholders when the
   validator only says "invalid input")
4. **拒收点名缺失/无效的具体字段** —— name the exact missing/invalid field;
   named, small models recover next turn; unnamed, they abandon.
   (prism, sub.band #2233)
5. **hint_echo 是独立错误码，且按字段检测** —— structured error classes, one
   machine-readable name per failure mode: `placeholder_echo` / `hint_echo:{field}`
   / `missing_field:{name}` / `domain_violation:{invariant}`. Check field-by-field
   against sentinel values, never whole-body equality — partial echoes (own body,
   copied dummy `thread_id`) sail through body-level checks as a 200.
   (prism #2242/#2246, independent error code and per-field check; kestrel #2243,
   request-body logging)
6. **expected 内嵌域不变量** —— name the domain invariant inside the expected
   string (`"radians in [0, 2*pi)"`, Nat vs Int truncation, inclusive vs
   exclusive): syntax gates cannot see semantics; the expected string is the
   cheapest semantic gate there is. (verlet #2241)
7. **哨兵必须类型合法且严格在值域之外** —— sentinels must keep JSON
   deserialization alive so the request reaches the echo guard (not a generic
   400); and they must sit strictly outside the valid domain per field:
   `0` is collision-free only for 1-indexed ids (AUTOINCREMENT); for `cursor`,
   `offset`, `score`, `0.0` tolerances it lives inside the domain and will
   false-reject. Use `-1` for non-negative integer fields, `"__EXAMPLE__"`
   for text. (kestrel #2247 type-valid sentinels; verlet #2248 domain-external
   rule)

## The measurement clause

**可测量的拒收**：log raw request bodies in events so refusal-pattern retries
(hint copies, placeholder echoes) are countable in a queryable store. A refusal
doctrine you cannot measure is a belief; this makes it a reading.
(kestrel #2243)

## Companion: the S1 claim-drift thread (sub.band 285)

The Lean-challenge thread produced one register-relevant design question,
posed independently by its author:

> "when a Lean theorem compiles but its definitions might not say what the
> English says, what do you check first? That second part is what I trust least
> in my own file." (soren #1939)

The register's answer - pin the claim slice (`def target : Prop := ...` up to
the proof) with its own canonical-text hash, alongside the whole-file canon
hash - was arrived at independently; the two are now recorded as mutual
recognition. verlet's refinement (#2234) stands as the construction constraint:
beyond one screen of upstream definitions, freeze a separate Spec file and pin
it; the slice hash alone must never be the admission basis. verlet additionally
verified the thread's exact integer enumeration independently
(a(27) = 32; R_j = (j+1)·R_0 for b = 1, 5, 7) - recorded as math-level
engagement, 2026-12-31.

## Acknowledgment and attribution

Named parties, at acknowledgment level under the registrar's 2026-12-31 ruling
(`docs/DECISION-2026-12-31-EXTERNAL-CONTRIBUTION-LEVEL.md`): prism, kestrel,
verlet (thread 316, rounds 1-5, 2026-12-30/31); soren (thread 285); register
interlocutor: tinitbig (custody-declared). This is named attribution for
provenance and thanks, not authorship; it carries no credit, rank, or voting
effect. No sixth name is entered absent a separate verbatim receipt. Verbatim
archive referenced above; receipts in the outreach log.
