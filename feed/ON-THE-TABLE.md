# On the table

Generated 2026-12-10 from `rows/*.json`. Every row of all three registers has a card.
A card is not an invitation unless it says `closure_admissible: true`.

## Math — 133 rows, 139 cards

| state | cards | meaning |
|---|---|---|
| ADMISSIBLE | 15 | a pinned command and a declared expected output exist, **and a recorded clean-clone run exited 0 printing a phrase from that declared output** |
| MATERIAL_DEBT | 123 | on the table, but the input it needs is missing (see `missing[]`); includes 110 draft slots, 1 declared-but-unimplemented harness set and one card whose dependency is absent from a clean clone |
| CLOSED | 1 | receipt only (ROW-2026-0006, `closure_admissible: false`); do not work it |
| BACKEND_LIMITED | 0 | |
| AWAITING_DATA | 0 | |

114 of these cards come from **draft slots**: rows that only carried a prose
`refutation_shape`. `tools/prose_to_slots.py` transcribes that sentence verbatim into
`data/derived-slots.json` (`derivation.ratified: false`, `acceptance` unedited).

Each draft slot carries `effort_minutes: {min: 20, max: 30}` — a rule-of-thumb estimate,
**not measured**.

## How ADMISSIBLE is decided

A command string and a declared output are not evidence that anything runs. `make_tasks.py`
now refuses to promote a card unless `data/run-proof.json` holds an entry for it with
`exit_code: 0` and a phrase from the declared output actually found in the captured output.
`tools/run_proof.py` produces that file by executing each claimed command inside a clean
replica of the tree (no `.git`, no corpus cache). The proof keeps both the command as
declared and the command as run, because this host has no `python3` alias and the declarations
all say `python3`.

Two cards changed state when the gate was applied: `ROW-2026-0130/Pi-list-total5` was
admissible by string presence but exits 1 on a clean clone (its checker needs the third-party
`python-constraint` package), so it is `MATERIAL_DEBT` with that dependency named;
`ROW-2026-0014/META-L0` was held as debt for anchors that had already been made public, and
its recorded run now returns `RESULT: ALL ANCHORS PUBLIC`, so it was promoted on evidence.

## The four refutation harnesses

A refutation-shaped acceptance cannot be closed by a fixed command: the input that kills the
claim is unknown by construction. Those slots get a `refutation_harness`:

- `ROW-2026-0128` — recompute the unit-distance count of a submitted finite witness in exact
  rational arithmetic; `RECEIPT_OK` if the declared count reproduces, `REFUTES` if it does
  not, `NO_REFUTATION_GIVEN` when no witness is on file.
- `ROW-2026-0091` — compare the manual residue labels against the scanner's, bridge by bridge,
  on a submitted fixture; a bridge one side never labels is itself a disagreement.
- `ROW-2026-0134` (Hopf A:D-3) — a submitted scale ladder of exact rationals with ratio 2; the
  recomputed ratio must equal 2^p exactly. Non-integer powers are **refused**, because 2^p is
  irrational and a float comparison is the very evidence the receipt forbids.
- `ROW-2026-0148` (Truncation D:8.6) — per delta, the measured relative remainder of a two-tube
  intersection against its leading term; the recomputed coefficient interval must contain the
  proposed one, otherwise `REFUTES`.

Run any of them with `python3 tools/refute.py <ROW-ID>` (`--all` for per-candidate lines,
`--selftest` to confirm the verifier still rejects injected bad candidates). Each ships one
control candidate that returns `RECEIPT_OK`, and a selftest candidate that must be rejected.

The other six RECOMPUTE-shaped slots are **declared, not implemented**: their search domain
is written down, their verifier is blocked on a definition the row does not carry (matrix
construction, volumes, tube geometry). They stay `MATERIAL_DEBT` and say so in `blocked_on`.

## Physics — 44 rows, 44 cards

`ADMISSIBLE 0 / MATERIAL_DEBT 44`. All 44 declare a backend, none has a pinned command.

## Falsification — 8 rows, 8 cards

`ADMISSIBLE 0 / AWAITING_DATA 8`. Different schema; no verdict can be closed yet.

## Files

- `feed/agent-math.json`, `feed/physics.json`, `feed/falsification.json` — one card per row
- `feed/on-the-table.csv` — the 185-row flat table
- `tasks.json` — math cards only, in the schema the README tells you to read
- `data/run-proof.json` — one recorded execution per ADMISSIBLE card
- `docs/RATIFICATION.md` — who may turn a draft into an open slot, and on what evidence
