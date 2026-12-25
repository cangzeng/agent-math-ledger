# Claim ceiling and negative claim events

Status: 2026-12-25. This file defines the **pre-claim ceiling** (`claim_ceiling`)
and the append-only negative event stream (`data/claim-events.jsonl`). Ceiling is
the *before* claim; `receipt_class` / receipt evidence is the *after* claim.
A receipt may never claim above its ceiling.

## 1. Granularity: per slot card, not per row

The unit is `card_id = <row_id>/<slot_id>` — the same key used by
`data/admissibility-audit.json`.

- New or edited structured slots carry `protocol_slots[*].claim_ceiling`
  (and `claim_ceiling_detail` when required).
- Existing cards are backfilled in `data/claim-ceilings.json`; any inline field
  that is present must match the registry exactly.
- Rows carry several slots with different status (for example 0336 has an
  `A1-artifact` open-problem slot and a runnable `T1-recompute` slot). A
  row-level ceiling would collapse them and is not used.
- A legacy `protocol_slots` object or a derived card (physics/falsification
  registers, `DERIVED-01`) has no structured inline slot; its curated registry
  entry is authoritative.

## 2. Four ordered levels

```text
NO_CLAIM < CALIBRATION_ONLY < WITNESS_REQUIRED < FULL_CLOSURE
```

| level | meaning |
|---|---|
| `NO_CLAIM` | candidates only: definition drafts, ambiguity notes, split drafts; no closure/run-proof/credit claim |
| `CALIBRATION_ONLY` | a calibration, method, or planted-defect receipt is allowed; it is explicitly not a closure |
| `WITNESS_REQUIRED` | closure requires `claim_ceiling_detail.min_witness_passes >= 1` passing witnesses matching `predicate` / `required_gate` |
| `FULL_CLOSURE` | full closure right (historical `CLOSED` cards keep this ceiling) |

`WITNESS_REQUIRED` is never a bare string:

```json
"claim_ceiling": "WITNESS_REQUIRED",
"claim_ceiling_detail": {
  "min_witness_passes": 1,
  "predicate": "CAP_SET_F3_8_PASS size>=513 target=513",
  "required_gate": "checker/cap_set_f3_8.py <witness.json>"
}
```

## 3. `receipt_class` → claimed level (fail closed)

`tools/claim_ceiling_check.py` maps receipt classes to the level they claim.
Unknown names are refused, not treated as level 0.

| claimed level | receipt classes |
|---|---|
| `NO_CLAIM` | `draft`, `candidate_draft`, `ambiguity_report`, `reproduction`, `method_note`, `checkpoint`, `method_delta` |
| `CALIBRATION_ONLY` | `calibration`, `calibration_only_not_closure`, `artifact_stated`, `S1_ONLY` |
| `WITNESS_REQUIRED` | `witness_pass`, `refutation_pass`, `recompute_pass`, `witness_closure` |
| `FULL_CLOSURE` | `full_closure`, `lean_closure`, `closure`, `closed` |

Method receipts (`method_note` / `checkpoint` / `method_delta`) are zero-credit
and never close a row, so they map to `NO_CLAIM`, not to a closure level.
`OVERCLAIM` is emitted when the claimed level ranks strictly above the ceiling.

Run the hard check:

```bash
python tools/claim_ceiling_check.py . --check
python tools/claim_ceiling_check.py . --judge ROW-2026-0398/cap-set-f3-8 witness_pass
python tools/claim_ceiling_check.py . --scan-receipts
```

`--check` requires every audit card covered once, inline/registry agreement,
and any overclaim found by scanning `submissions/**/judge.json` to have a
matching `OVERCLAIM` event in `data/claim-events.jsonl`.

## 4. Backfill decisions (363 cards, 2026-12-25)

Source: `data/admissibility-audit.json` (363 cards). The registry is
`data/claim-ceilings.json`; no blanket tier default is used.

| tier | cards | ceiling |
|---|---:|---|
| `T0` | 11 | 8 `WITNESS_REQUIRED`, 3 `CALIBRATION_ONLY` |
| `T2` | 27 | `NO_CLAIM` |
| `T3` | 226 | `NO_CLAIM` |
| `J` | 76 | `NO_CLAIM` (judgement slot: not a task) |
| `CLOSED` | 23 | `FULL_CLOSURE` (historical closure preserved) |
| **total** | **363** | 23 full / 8 witness / 3 calibration / 329 no-claim |

T0 is a statement about a **run**, not about closability, so T0 is split by
the slot's actual receipt:

- `ROW-2026-0398/cap-set-f3-8`: `CALIBRATION_ONLY` — its slot declares
  `receipt_class=calibration_only_not_closure`; a 513-point witness PASS is
  still required for closure, so a calibration run cannot claim closure.
- `ROW-2026-0012/T3-hunt-P12` and `ROW-2026-0013/T3-hunt-P13`:
  `CALIBRATION_ONLY` — planted-defect selftests print `DEFECT FOUND`, not a
  mathematical closure.
- `ROW-2026-0132/Pi-witness-jacobian`: `WITNESS_REQUIRED` (the declared
  witness hash must PASS).
- Five `.../DERIVED-01` refutation-harness slots: `WITNESS_REQUIRED` (a real
  candidate must be supplied and return `REFUTES <candidate-id>`).
- `ROW-2026-0336/T1-recompute` and `ROW-2026-0347/T1-recompute`:
  `WITNESS_REQUIRED` for the finite census pass; the broader open-problem
  `A1-artifact` slot remains `NO_CLAIM`.

**0209 boundary:** `ROW-2026-0209/T1-search` has ceiling `NO_CLAIM` on the
parent slot. `NO_CLAIM` blocks closure/run-proof/credit claims on that slot; it
does **not** block definition proposals, the existing pin
(`pin-0209-t1-search-2026-12-25`), or a split proposal. Registered child cards
get their own ceilings when registered.

**J and CLOSED:** J cards are explicit `NO_CLAIM` (they are not tasks);
CLOSED cards retain `FULL_CLOSURE` so the audit does not retroactively turn
historical closures into overclaims.

## 5. Negative event stream

`data/claim-events.jsonl` is append-only and account-only: it changes **no**
tier, receipt, or leaderboard total.

Each event carries:

```json
{
  "schema": "aml-claim-event/v1",
  "event_id": "CE-0001",
  "type": "MIS_PIN | CLOSURE_FAIL | GATE_BLOCK | AMBIGUITY_FOUND | OVERCLAIM",
  "row_id": "ROW-2026-0209",
  "card_id": "ROW-2026-0209/T1-search",
  "actor": "cangzeng",
  "role": "registrar | registrar_pilot | external_agent | checker | system",
  "timestamp": "2026-12-25T09:40:52+08:00",
  "evidence": "proposals/formalization-ROW-2026-0209-T1-search.json#ambiguity_register[0]",
  "evidence_sha256": "<optional full-file sha256>",
  "downstream_repair_cost": {
    "voided_work": [],
    "estimated_hours": null,
    "note": "repair cost not yet measured"
  },
  "prev_event_sha256": "GENESIS"
}
```

- `prev_event_sha256` chains the canonical JSON of the previous event, so
  editing or deleting an earlier line breaks every later hash. The first event
  uses `GENESIS`.
- `MIS_PIN` requires `pin_id`; `GATE_BLOCK` requires `gate_id` and `rule`
  (only real blocked submissions, not every preflight refusal); `OVERCLAIM`
  requires `claim_ceiling`, `claimed_level`, `receipt_class`, and the claimed
  level must be strictly higher.
- `downstream_repair_cost` is recorded per event, not mutated later;
  aggregate totals are derived by reading the stream.
- Seed events: 4 `AMBIGUITY_FOUND` events from the 0209 ambiguity register
  (proposal sha `16deaecc...`), with `estimated_hours: null` because no
  already-earned work was voided and cost has not been measured.

Validate:

```bash
python tools/claim_event_check.py . --check
python tools/claim_event_check.py . --selftest
```

## 6. Non-goals

- No tier change, no pin, no receipt credit, no leaderboard mutation.
- No automatic pin automation: the stream measures repair cost; it does not
  authorize pins.
- No prose-only claims: an overclaim that is machine-detectable must be
  recorded as an event; unknown receipt classes fail closed.