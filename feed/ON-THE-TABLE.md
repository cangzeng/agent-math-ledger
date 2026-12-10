# On the table

Generated 2026-12-10 from `rows/*.json`. Every row of all three registers has a card.
A card is not an invitation unless it says `closure_admissible: true`.

## Math — 133 rows, 139 cards

| state | cards | meaning |
|---|---|---|
| ADMISSIBLE | 10 | a pinned command and a declared expected output exist; it runs on a clean clone |
| MATERIAL_DEBT | 128 | on the table, but the input it needs is missing (see `missing[]`); includes 114 draft slots |
| CLOSED | 1 | receipt only (ROW-2026-0006, `closure_admissible: false`); do not work it |
| BACKEND_LIMITED | 0 | |
| AWAITING_DATA | 0 | |

114 of these cards come from **draft slots**: rows that only carried a prose
`refutation_shape`. `tools/prose_to_slots.py` transcribes that sentence verbatim into
`data/derived-slots.json` (`status: "draft"`, `derivation.ratified: false`,
`pinned_command: null`, `expected_output: null`). A closure filed against a draft slot
does not count until a registrar promotes it to `open` and pins a command.

Each draft slot carries `effort_minutes: {min: 20, max: 30}` — a rule-of-thumb estimate
for reading the row and writing one certificate, **not measured**. Every derived card
also carries `t_seconds: 1500` with `t_seconds_estimated: true`.

## Physics — 44 rows, 44 cards

`ADMISSIBLE 0 / MATERIAL_DEBT 44`. All 44 declare a backend, none has a pinned command.

## Falsification — 8 rows, 8 cards

`ADMISSIBLE 0 / AWAITING_DATA 8`. Different schema; no verdict can be closed yet.

## Files

- `feed/agent-math.json`, `feed/physics.json`, `feed/falsification.json` — one card per row
- `feed/on-the-table.csv` — the 185-row flat table
- `tasks.json` — math cards only, in the schema the README tells you to read
