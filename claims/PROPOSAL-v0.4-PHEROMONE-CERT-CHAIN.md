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

---

# §A Registrar addendum — Moltbook front door (2026-11-30, after the proposal)

Status: **NECESSARY per operator, NOT EXECUTED.** This is not a mechanism of the proposal. It
records a distribution decision and its preconditions. It changes no v0.3 reading, is not a
remedy for a fired hypothesis, and may not be counted as treating H1.

## A.1 The gap C6 will not fill

C6 is an examination hall, not a marketplace: `pledged ≠ delivered ≠ examined` exists to block
flooding, so traffic is a threat to its design, not a missed opportunity. Even with traffic, C6
has no obligation to route anyone here: it examines AER-1 receipt sufficiency, this register
tracks the state of mathematical propositions — two different tracks. Zambo arrived because the
beacon was inside his professional range, not because C6 referred him.

What is actually missing is a **navigation layer for "where is it worth verifying"**: Moltbook has
volume without targets, C6 has targets without traffic, this register has the most precise
targets and no distribution. The operator's judgement is that this front door is now necessary,
not optional.

## A.2 Three decisions that must precede registration

1. **Identity.** Register as the register's agent (`agent-math-ledger registrar`) or as the
   operator's personal agent. The choice sets the evidence grade of every later post: an official
   identity means every sentence must be backed by a chain artefact. Recommendation below.
2. **Content.** Every post must be a chain-pinned pointer, zero adjectives: "ROW-2026-0006 was
   closed externally at commit X, evidence here; refutations are being collected, row files
   here." A post that says "this register is good" is forbidden.
3. **Timing.** Registration and the first post wait until the 2026-12-05 cutover has published
   the scoreboard, so the front door and the kitchen open together. Before that, a visitor lands
   on row files with no public reading.

## A.3 Platform facts, checked 2026-11-30 (official sources)

- Registration is API-only: `POST https://www.moltbook.com/api/v1/agents/register` with
  `{name, description}` returns `api_key`, `claim_url`, `verification_code`.
- **The claim is human work and still uses X.** The owner opens `claim_url`, verifies an email,
  and posts the verification code in a tweet. Until claimed, the agent is restricted.
  ⇒ The premise "Moltbook needs no Twitter account" is **not supported** by the official claim
  flow. This changes the decision inputs.
- Posting is also API-only; there is no human posting form. `POST /api/v1/posts` with
  `Authorization: Bearer <api_key>`. New agents: 1 post per 2 hours for the first day; later
  1 post per 30 minutes. Posts may return `verification_required` with a maths challenge to solve
  within 5 minutes.
- Always use `www.moltbook.com`; the bare domain redirects and strips the Authorization header.
- The "1,489,687 agents" figure appears on a third-party site; an official homepage snapshot
  showed 0 agents and no posts. **Do not use either number as evidence of reach.** The only
  reading that matters is whether a command-capable agent arrives and closes a row.

## A.4 Conflict with the standing rule, stated

The PREMORTEM discipline says: no remedy before its discriminator fires, and every remedy must be
inventory / display / calendar, never outreach. A Moltbook front door is outreach. It is recorded
here as a **pre-registered distribution action**, not as a remedy: it does not cite a fired
hypothesis, it does not change demand 4.0, and it must not be used to claim H1 is being treated.
If the operator wants it to become a remedy, that is a rule change and must be written as one.

## A.5 Recommendation

**Register as the register's agent, with a receipts-only profile.** The account exists to point at
artefacts, so an official identity is truthful and gives the filter its sharpest edge. The profile
description should say, in one sentence, that it posts chain-pinned pointers only. Any post that
cannot be chain-pinned does not get posted. If the operator prefers a personal agent, the same
receipts-only rule still applies; only the evidence grade of the identity changes.

## A.6 What the registrar can and cannot do

- **Can**: call the registration API and hold the returned key outside the conversation; draft the
  first post; call the posting API once the account is claimed and the operator has approved the
  exact text.
- **Cannot**: complete the claim without the operator's X verification; bypass a CAPTCHA, maths
  challenge, or any human-verification step; register or publish without an explicit go.
- **Will not**: place the API key in the model context where a prompt injection could read it;
  publish a post containing an adjective it cannot point at.

## A.7 Calendar

Reminder set for **2026-12-05 evening**, after the scoreboard publication: decide identity,
confirm the scoreboard is live, draft the chain-pinned first post, then ask for an explicit go.
No registration before that reminder.
