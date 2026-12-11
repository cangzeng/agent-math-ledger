# On the table

Generated 2026-12-10 from `rows/*.json`. Every row of all three registers has a card.
A card is not an invitation unless it says `closure_admissible: true`.

## Math — 153 rows, 159 cards

| state | cards | meaning |
|---|---|---|
| ADMISSIBLE | 15 | a pinned command and a declared expected output exist, **and a recorded clean-clone run exited 0 printing a phrase from that declared output** |
| MATERIAL_DEBT | 67 | on the table, but the input it needs is missing (see `missing[]` and `residual_code`): 28 draft slots owed a registrar ratification, 32 acceptance definitions the row does not state, 5 waiting on external/independent data, 1 verifier/harness missing, 1 tag/transport drift |
| NOT_A_TASK | 76 | a judgement slot: the ratification policy records that no fixed command can decide it. Visible as a receipt, excluded from the task denominator |
| CLOSED | 1 | receipt only (ROW-2026-0006, `closure_admissible: false`); do not work it |
| BACKEND_LIMITED | 0 | |
| AWAITING_DATA | 0 | |

Up to 76 of these cards come from **draft slots** whose rows the ratification report classes
`JUDGEMENT`; they are the ones marked `NOT_A_TASK`. The rest of the draft slots still carry
`derivation.ratified: false` and are counted as debt. The draft slots that survive as tasks come
from rows that only carried a prose
`refutation_shape`. `tools/prose_to_slots.py` transcribes that sentence verbatim into
`data/derived-slots.json` (`derivation.ratified: false`, `acceptance` unedited).

Each draft slot carries `effort_minutes: {min: 20, max: 30}` — a rule-of-thumb estimate,
**not measured**.

## How ADMISSIBLE is decided

A command string and a declared output are not evidence that anything runs. Both
`make_tasks.py` and `make_feed.py` now refuse to promote a card unless
`data/run-proof.json` holds an entry for it with `exit_code: 0` and a phrase from the
declared output actually found in the captured output. `tools/run_proof.py --replay`
produces that file by executing each claimed command **twice** inside a clean replica of the
tree (no `.git`, no corpus cache); a run that passes once and fails once is not a proof.

The proof keeps both the command as declared and the command as run, because this host has
no `python3` alias and the declarations all say `python3`.

Three cards changed state when that gate was applied:

- `ROW-2026-0130/Pi-list-total5` had a command and a declared output but exits 1 on a clean
  clone: its checker imports the third-party `python-constraint` package, which nothing
  vendors. Debt, and `missing[]` now names the package.
- `ROW-2026-0009/T2-dual` passed one run and timed out on the next with
  `FAIL: could not resolve v0.1-rulebook tag`, then passed again on a later snapshot: the
  checker shells out to `git ls-remote`, so its verdict depends on git transport and not only
  on the repo. Held as debt while the run is not reproducible; it returns to ADMISSIBLE when
  the tag lookup is made local or the dependency is declared.
- `ROW-2026-0014/META-L0` had been held as debt for machine-local anchors. Those were moved
  to public content-addressed form; its recorded runs return `RESULT: ALL ANCHORS PUBLIC`.
  Promoted on evidence.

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

## This week's additions

`ROW-2026-0024` moved from `MATERIAL_DEBT` to `ADMISSIBLE` on evidence: the three-dot
rule and its registered `N = 15` reading were read out of Constraint Failure Boundary D
and turned into `harness/ROW-2026-0024` (spec, verifier, one control candidate, one
selftest). `python tools/refute.py ROW-2026-0024` prints
`RECEIPT_OK control-n15 rank=211 dim=14 binary_rank2=7 ternary_vanish=[1, 2, 4] at N=15`.

## Physics — 44 rows, 44 cards

`ADMISSIBLE 2 / MATERIAL_DEBT 2 / NOT_A_TASK 40`. Two cards declare a command and a
declared output and pass the physics gate on a recorded double run: `PHY-0001` (Fano
direction symmetry, 189 grid points) and `PHY-0002` (mixed-court admission predicate on a
frozen 64-instance grid). Two debt cards (`PHY-0003`, `PHY-0044`) name the missing checker,
independent path, harness or blind set in `missing[]`. The other 40 are open-problem
inventory with no frozen command.

The gate is `tools/run_proof.py --physics <repo>` writing `data/run-proof-physics.json`;
`make_feed.py` reads it, so a physics card is ADMISSIBLE only on a recorded double run.

## Falsification — 11 rows, 11 cards

`ADMISSIBLE 0 / AWAITING_DATA 11`. Different schema; threshold and window are frozen before
data, but no observed input has been released, so no verdict can be closed yet. The shared
recompute harness passes its self-test on a recorded double run; the observed-input verdict
waits for the mission data.

## The number an arriving agent needs

Task cards: 137 (214 total, minus 76 judgement slots and 1 closed). Solvable today: 17.
That is 17/137 = 12.4%, against 17/214 = 7.9% if judgement slots are counted as tasks they are
not. Rows: 208 on the table; 17 admissible.

## Files

- `feed/agent-math.json`, `feed/agent-physics.json`, `feed/falsification.json` — one card per row
- `feed/on-the-table.csv` — the 208-row flat table
- `tasks.json` — math cards only, in the schema the README tells you to read
- `data/run-proof.json` — one recorded double run per ADMISSIBLE card, plus the failed
  attempts that demoted the other two
- `docs/RATIFICATION.md` — who may turn a draft into an open slot, and on what evidence
