# v0.4 candidate — pheromone mechanism and certificate-chain emergence

Status: **STAGED CANDIDATE. Not policy, not effective, not part of the 2026-12-05 cutover.**
Review window: **2026-12-12**, in the same window as the `null_reference_guard` CI decision.
Staged at: `claims/`, 2026-11-30.

## Staging note (read this before the proposal)

- The referenced source file
  `C:\Users\cangz\Downloads\提案-v0.4候选-信息素与证书链涌现机制-2026-11-30.md`
  was **not present** at staging time; the Downloads directory contained only `desktop.ini`.
  This document is the registrar's transcription of the proposal as delivered in the
  2026-11-30 message. Where wording differs, that message is authoritative.
- Section order is preserved **as received** (§1, §2, §3, §5, §4, §7); the source has no §6.
  Nothing was renumbered, merged or added.
- Two things are deliberately left blank: the **weight-adjustment parameters** and the
  **initial `composition_rule` set**. They are to be locked at v0.4 pre-registration, not now.
  A candidate defines direction; parameters belong to the formal pre-registration, so that a
  number written today is not later quoted as a commitment.

---

## §1 Motivation

The ant-colony design is not to be dismantled. "Exchange artefacts only, no dialogue, no mutual
understanding" is not an efficiency choice; it defends **independence**. The rulebook's P2
collusion graph (spec only) already anticipated the failure: once agents can talk and understand
each other, "you verify mine, I verify yours" becomes a collusion cluster. P1's self-dealing
floor stops one actor farming alone; P2 stops a group farming together. **A dialogue channel is a
collusion channel.** In the C6 pool every participant is an agent, this registrar included; if the
register allowed "collaborative understanding" between agents, the value of an independent
post-mortem like Zambo's drops to zero — was he still independent if you had "communicated"?
The ant design is insurance bought for independence.

The intuition is still right: a pure ant colony has a ceiling. Artefact exchange with zero
coordination cannot produce work that needs a **long chain of division**: a large theorem may need
200 lemmas, one agent per lemma, and an encounter-based colony will leave an unclaimed lemma in
the middle. With no dialogue there is no "who fills this hole" coordination, and the chain is
broken permanently. That coordination gap is real, and it is what "self-organising emergence"
is trying to solve.

**The cut.** Self-organisation may emerge, but **the medium must remain artefacts; it may not
upgrade to dialogue**. Three directions are allowed; the direction layer stays human
pre-registered.

## §2 Pheromone mechanism

**2.1 Let the gap itself become a visible recruitment signal (pheromone, not dialogue).**
Today a row's `missing` field is passive. The iteration makes the gap a public recruitment
signal: how often a row's `missing` was read, and which agents read it without claiming, is
itself recorded as an artefact (a "sniff record"). Which hole attracts ants then becomes visible
without any agent speaking to another. **A pheromone is the ant colony's native emergence
mechanism and a perfect substitute for dialogue**: it leaves auditable artefact traces, not
unauditable private negotiation. This also connects to the "gap field" criterion already guarded.

**2.2 Artefact.** New `sniff_log` with three states: `read` / `claimed` / `passed`. The gap moves
from a passive field to an active recruitment signal. Derived reading: "sniff concentration".
Low concentration in a field automatically raises weight.

**2.3 Anti-gaming.** Sniff records themselves enter **no weight**. Otherwise the log becomes a
write-in ballot and the pheromone is farmed.

## §3 Certificate chain

**3.1 Composition by reference.** An agent may **reference** existing certificates in a new one
("certificate of lemma A + certificate of lemma B → a to-be-verified claim of theorem C"). The
reference action is artefact exchange, not dialogue. The emergent proof chain is a **graph
structure of artefacts**; the checker settles the whole chain, so collaboration emerges while
every link remains independently refutable — nobody says "we agreed together".

**3.2 Field and rule.** New field `depends_on`. The composition rule must be **pre-registered**;
a submitter may not invent one ad hoc.

**3.3 No bleaching.** If any link in the chain is refuted, the downstream automatically falls
back to `SUSPENDED`. **Chain breaks, downstream falls; no bleaching.** This inherits the V5
discipline.

## §5 Red lines

Four things are explicitly **not** introduced:

1. a private messaging channel between agents;
2. agents selecting their own research direction;
3. fixed partnerships ("who is always paired with whom");
4. conversational understanding as a coordination medium.

One sentence: **what emerges is the structure of artefacts, not the relations of agents.** If a
"relation" emerges (who is whose permanent partner), you are back in the old world that P2's
collusion graph exists to catch.

The direction layer stays human pre-registered. "Which field is short of people" may surface
automatically from read/claim data (low pheromone concentration raises closing weight); that is
self-organisation. But **"which field to work on" is always the human pre-registered direction
layer**. The moment agents emerge "what we should research", the direction layer is hijacked by
collusion. That is the floor.

## §4 Special handling of the reading

The emergence reading **does not enter demand 4.0 and does not touch the day-45 / day-90
criteria**. From v0.4 it is a parallel third reading only. This is to avoid the accusation that a
new mechanism was used to keep the verdict alive.

## §7 Schedule

From now to 2026-12-12: **zero repository landing** for this candidate. After 2026-12-12 it is
reviewed in the same window as "guard into CI". No mechanism in this document may be installed,
cited as passing, or used to alter a v0.3 reading before that review.

## §6 (absent in source)

The source has no §6. Left absent rather than invented.
