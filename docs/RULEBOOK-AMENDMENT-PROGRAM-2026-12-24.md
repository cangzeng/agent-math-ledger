# RULEBOOK AMENDMENT — PROGRAM CONTAINERS (2026-12-24)

- Status: `ACTIVE` (registrar decision, 2026-12-24)
- Scope: `programs/PROG-YYYY-NNNN.json` as cross-ledger reference containers.
- Does not touch: any row state, `certificate_status`, `closure_allowed`, credit/demand accounting,
  official shard tables, shard reservations, CP pricing, or `CHANNEL-CONSTITUTION.md`.
- Companion files: `tools/programs_check.py`, `docs/PROGRAMS.md`, `programs/PROG-2026-0000.json`.

## P-1 Object and state machine

A `program` is a cross-ledger reference container. It is **not** a new settlement state: it
creates no closure, credit, demand, reservation, official shard, or pricing right. Row-level
gates remain solely responsible for `closure_allowed`.

Only the registrar may register, activate, suspend, or close a program. Lifecycle:
`PROPOSED → ACTIVE → SUSPENDED → CLOSED` (a `SUSPENDED` program may return to `ACTIVE` only
by registrar decision). Activation and every transition take effect only through a registrar
merge; no bot or checker automatically activates, suspends, or closes a program. Every
transition is recorded in the merge/amendment trail.

`target.row_id` is mandatory and must already exist in its ledger. An unregistered draft row
cannot be referenced. `PROG-YYYY-NNNN` files are listed in `docs/PROGRAMS.md`, which is the
single authoritative index.

## P-2 Arbiter appointment

The registrar may appoint one arbiter per program, or leave the arbiter unappointed
(`arbiter.fingerprint = null`). If appointed, the appointment is deterministically computed
from the `as_of` snapshot in `data/leaderboard.json` over the program's related rows using:

1. verified receipt count descending;
2. first-receipt timestamp ascending;
3. fingerprint lexicographic ascending.

The registrar has only two actions: appoint the top-ranked candidate under that rule, or
decline appointment with a written reason. Either action records a registrar reason string
that includes the snapshot sha256 in the amendment trail. Term length is 90 days, revocable
by the registrar; appointment and revocation are amendment-trail events. An unappointed
arbiter does not block program registration.

## P-3 Arbiter power boundary

An arbiter may issue only taste opinions `STRONG` / `WEAK` / `REJECT` on decomposition
proposals. An opinion is an independent artifact (its own document plus sha256); it may be
cited by a merge record or judge narrative, but it never enters the deterministic bytes of
`judge.json` and never rewrites machine output. An arbiter **must not** register rows, verify
signatures/keys, or close rows. The three non-delegable acts bind arbiters without exception.

## P-4 Conflict of interest

Conflict is defined conservatively and mechanically:

> conflict = (proposal target space) ∩ (official shards in which the arbiter holds a receipt
> or an active reservation inside this program) is non-empty.

`whole_space` intersects every official shard. Therefore an arbiter who holds any receipt or
active reservation in a program must recuse from every `whole_space` proposal in that program.
A conflicted opinion is invalid. The arbiter may still submit receipts inside the program,
but the related-actor marker is forced on. Any future narrowing (for example, counting only
active reservations within 48 hours) requires a new amendment.

## P-5 Zero settlement authority and stop-loss

A program **never** changes any row status, `closure_allowed`, credit, demand, official shard
table, reservation, or CP pricing. `stop_loss` is advisory escalation only: when a structured
`kill_if` condition matches, the checker/operator emits `kill_eligible=true` and notifies the
registrar; the registrar alone executes `ACTIVE → SUSPENDED`. Stop-loss never closes a row
and never suspends or closes a program automatically.

`stop_loss.kill_if` entries must be structured objects
`{"metric": str, "window_days": int, "op": one of <, <=, >, >=, ==, !=, "threshold": number}`.
Metrics are frozen in `tools/programs_check.py::METRIC_REGISTRY`; prose kill lines are refused.
Current registry entries:

- `method_receipts`: count of method receipts on program rows in the trailing window;
- `new_official_shards`: count of official shards added for program compute rows since registration
  or in the trailing window.

## 6. Machine gate PC1–PC6 (`tools/programs_check.py`)

| Gate | Predicate |
|---|---|
| PC1 | schema `aml-program/v1` valid; filename stem equals `program_id`; `program_id` unique under `programs/`; status in the P-1 enum |
| PC2 | every referenced row exists across math/physics/falsification ledgers; rows are non-terminal while status is `PROPOSED` or `ACTIVE`; `target.statement_sha256` equals the row pin; `prophecy_rows` are FAL rows; `compute_rows` are math rows |
| PC3 | if status is `ACTIVE`, every `prophecy_rows` entry has a frozen observation window (`frozen_window` with non-empty `observation_window`, `registered_at`, `data_unblinding_at`; a boolean `window_frozen=true` is also accepted if present) |
| PC4 | each non-empty `compute_rows` entry has a parseable coverage denominator in `docs/COMPUTE-<row_id>.md` (official shard table); empty `compute_rows` is allowed and requires no denominator |
| PC5 | if an arbiter is appointed (and status is not `CLOSED`), the fingerprint is an active `ed25519` key in `data/keys-registry.json` |
| PC6 | `stop_loss` fields complete and every `kill_if.metric` is registered in `METRIC_REGISTRY` |

`target.statement_sha256` pin derivation is deterministic: use an explicit `statement_sha256`
field if present; otherwise SHA-256 over UTF-8 of `proposition_registration.statement_en`
(falling back to `object_registration.statement_en` or `prophecy_statement`). No placeholder is
accepted. `PC0` (unreadable file / invalid JSON) exits with code 2; PC1–PC6 refusal exits 1;
all six passing exits 0. Judge JSON is deterministic and carries `program_effect` stating the
zero-settlement boundary.

## 7. Registration workflow

1. The target row exists in its ledger; compute the statement pin by the rule above.
2. Add `programs/PROG-YYYY-NNNN.json` and update `docs/PROGRAMS.md`.
3. Run `python3 tools/programs_check.py --root . --program programs/PROG-YYYY-NNNN.json --json`;
   require exit 0 and inspect `checks`.
4. The registrar merges the PR. Merge is the activation event; the checker never activates.
5. `data/leaderboard.json` / board display references the authoritative list in
   `docs/PROGRAMS.md` without copying program state into settlement accounting.