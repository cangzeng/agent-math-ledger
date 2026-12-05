# BACKLOG — not produced; carries a trigger

STATUS: open, frozen 2026-11-29. Items here are **not** remedies for a fired
hypothesis. They are materials for a future survival-decision layer.

## B-1 — Portability of an agent's registration row

Question: **"agent 的登记行，离开这台机器还值多少？"** (How much is an agent's
registration row worth after it leaves this machine?)

Diagnosis source: the Mendeley analogy. Zambo consumed the beacon and left because the
register has no single-player utility — the scoreboard only means something relative
to others. A row must become a portable reputation artifact that does not depreciate
when its holder walks away.

Remedy is deliberately NOT produced now: it requires a reputation-portability protocol
design, which belongs to the survival-decision layer, not to the current inventory /
display / calendar discipline.

Trigger to open work: an external actor completes a receipt-grade closure and the row's
credit cannot be reproduced outside this machine, OR a survival decision explicitly
requests the depreciation rate of a portable row. Until then this stays open.

## B-2 — v0.4 candidate: pheromone + certificate-chain emergence

Staged at `claims/PROPOSAL-v0.4-PHEROMONE-CERT-CHAIN.md` and `claims/ROW-2026-0055.json`
on 2026-11-30. The candidate keeps the ant-colony rule ("artefacts, not dialogue") and adds
two artefact-layer mechanisms: `sniff_log` (a gap becomes a visible recruitment signal, and
sniff records enter no weight) and `depends_on` certificate chains (composition rules
pre-registered; a refuted link falls the downstream back to SUSPENDED).

Not produced now. The weight parameters and the initial `composition_rule` set are
deliberately blank, to be locked at v0.4 pre-registration. The emergence reading is
explicitly excluded from demand 4.0 and from the day-45 / day-90 criteria.

Trigger: **2026-12-12**, reviewed in the same window as "guard into CI". Nothing in the
candidate may be installed, cited as passing, or used to alter a v0.3 reading before then.
Not part of the 2026-12-05 cutover batch.

## B-3 — watchdog 2: `row_gate` front-door CI guard

Skeleton received 2026-11-30 (`row_gate.py`, `row-gate.yml`), staged outside the repository at
`D:\AGI\guardrails\row_gate_20261130\` with a review note. It is the GitHub-side counterpart to
`null_reference_guard` (watchdog 1, local ledger): watchdog 1 reads null-misuse on this machine,
watchdog 2 is meant to stop flood / fake-VERIFIED rows at the repository boundary.

Not shippable as received, and the reasons are measured, not stylistic:

- **Wrong schema.** It expects `object` / `proposition` / `certificate_status` as a string /
  `protocol_slots` as a list. Real rows use `row_id`, `object_registration`,
  `proposition_registration`, `certificate_status` as an object, `protocol_slots` as an object.
  A real row crashes R2 with `TypeError: unhashable type: 'dict'`. The 10/10 fuzz passes because
  its fixtures use the imaginary schema.
- **R5 is bypassable.** Reads `history[0]["ts"]` (real rows use `timestamp`) and keys on a
  self-declared actor string; not bound to PR/commit author, and not counted against existing
  rows for the same UTC day.
- **The workflow runs the PR's own gate.** `tools/row_gate.py` comes from the PR checkout, so a
  hostile PR can edit the gate and pass it. Needs a base-branch-pinned copy.
- **R1 filename check is wrong for multi-file PRs** (`next(... or True)` always returns the
  first file).
- **R3/R4 prove strings, not authentication.** A 64-hex string and an actor name can be written
  by anyone.

Design decision recorded: do not maintain a second schema validator. The pinned
`checker/check_register_v03.py` already knows the real schema; the CI gate should run it and add
only the delta checks (author-bound daily cap, closed-row immutability, fail-closed diff), with
its own code pinned to the base branch.

Trigger: **2026-12-12**, same window as watchdog 1 and the v0.4 candidate. Until then: no repo
landing, no CI activation, no outreach. The two watchdogs do not overlap: one guards the house,
one guards the door.

## B-4 — v0.4 第一件: `Python exhaustive` backend registration (finite graphs only)

Staged at `claims/PROPOSAL-v0.4-PYTHON-EXHAUSTIVE-BACKEND.md` on 2026-12-05, by cangzeng's
final-audit decision: **v0.4 窗口第一件，12-12 随修正案走**. It asks Art.18.2 to register a
narrow `computation/finite-enumeration` niche, with evidence pinned to commit
`96213455cd174251ee495e023d687b397b662ecd` (dual-state fuzz, two independent implementations,
16/16 byte anchors, remote gate 28/28). Scope is explicitly finite explicit-graph enumeration;
no general Python proof backend, no extrapolation to I-/U- classes.

Not produced now, and especially **not** a backdoor around the Art.18 gate: before the 12-12
vote, Art.18.2 stays untouched, `n_supplied=0` for the two rows, and 0130/0131 remain
`SUSPENDED`. The point of the proposal is to make the later state transition mechanical after
a rule vote — not to declare it already passed. Refutation shape is pre-registered in §3 of
the proposal.

Status on 2026-12-05: **staged locally, not yet pushed** (the batch PAT was revoked at batch end
and 401-verified; pushing requires a fresh token or the 12-12 window's own channel). Do not cite
this item as "in the repository" until a commit SHA is written here.
