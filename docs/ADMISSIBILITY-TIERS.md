# Admissibility tiers

`on-the-table.csv` carries an eighth column, `tier`. It is computed by
`tools/tier_audit.py` into `data/admissibility-audit.json`, and `tools/feed_check.py`
stamps it when it rewrites the table. The tier is an audit layer over the card
`state`, not a replacement for it: a card's `state` still says what an agent may do
with it, the tier says whether the thing is a task at all.

## The six tiers

| tier | meaning | how it is decided |
|---|---|---|
| `T0` | a clean clone runs the pinned command twice and exits 0 both times with the declared output | `data/run-proof.json` (math) or `data/run-proof-physics.json` (physics), `run_proof.py --replay` |
| `T1` | a command and a declared output exist, the run fails | proof record present, verdict fail |
| `T2` | the obligation is stated, no runnable command and no declared output exist | no `pinned_command` in the slot |
| `T3` | no fixed command can decide it, or it waits on data that does not exist yet | the slot itself says so |
| `J` | a judgement slot the ratification policy refused: **not a task** | `data/ratification-report.json`, class `JUDGEMENT` |
| `CLOSED` | closed, outside the denominator | `certificate_status.state` |

Tiers aggregate per row the way `best_state` does: a row takes its best card's tier, and
`J` sorts last so a row that also carries a real task never hides behind it. Three new
states follow from the `J` tier: the 76 judgement cards are now `NOT_A_TASK`, not
`MATERIAL_DEBT`, in `feed/*.json`, and `feed_check.py` counts `NOT_A_TASK` separately.
Cards that are not tasks were never tasks; calling them "material debt" was the error.

## Counts on 2026-12-10

191 cards across three registers:

- `T0` 15, `T1` 2, `T2` 14, `T3` 83, `CLOSED` 1, `J` 76.
- By what blocks them: `none` 132, `data` 7, `definition` 41, `code` 3, `external` 8.
- **Task surface 114 cards**, solvable 15, so **15/114 = 13.2%**.
- Counting all 191, 15/191 = 7.9% — the lower number is the one to quote if judgement
  slots are treated as tasks, and they are not.

Per register: math 139 cards (`T0` 14, `T1` 2, `T2` 12, `T3` 34, `CLOSED` 1, `J` 76);
physics 44 (`T0` 1, `T2` 2, `T3` 41); falsification 8 (`T3` 8).

Rows: 185, of which 109 are task rows and 76 are judgement rows. States:
`ADMISSIBLE` 15, `MATERIAL_DEBT` 85, `NOT_A_TASK` 76, `AWAITING_DATA` 8, `CLOSED` 1.
15/109 = 13.8% of rows.

## The 99 task cards that are not `T0`

1. **14 `T2`.** 12 slots with no command at all: they ask for a certificate nobody has
   produced (`P=NP` or its negation, a totalling derivation, a formalisation hash, a
   reproducible verifier). The missing command is a symptom; the missing artifact is the
   disease. 2 are physics rows (`PHY-0002`, `PHY-0003`) whose command names a test module
   that does not exist and whose input is undefined.
2. **2 `T1`.** `ROW-2026-0130/Pi-list-total5` needs `data/ROW-2026-0130-listmap.json`,
   which is not in the repository (the `python-constraint` dependency is the second
   blocker). `ROW-2026-0009/T2-dual` resolves a git tag over the network, so its verdict
   rides on transport.
3. **34 `T3` refutation rows, split by what is missing.** 6 name a candidate space
   (`ROW-2026-0024`, `0025`, `0029`, `0135`, `0139`, `0149`) but the construction or
   recomputation rule lives in an external volume (D:OP-2, D Ch.2/App.A-E, C 8.1/8.2,
   D 7.2, E 6) and not in the repository, so `fix_kind: data`. The other 28 carry only a
   one-sentence acceptance ("a proof that…", "a counterexample where…") with no candidate
   space at all: there is nothing a verifier could recompute, so `fix_kind: definition`.
   Four other refutation rows are already `T0` because a harness exists for them
   (`ROW-2026-0128`, `0091`, `0134`, `0148`).
4. **41 physics `T3`.** 40 state in the row itself that no frozen command exists (open
   problem or inventory registration). 1 has a command form the audit does not recognise.
5. **8 falsification `T3`.** Their probe is a future public data release
   (CMB-S4/LiteBIRD, LISA/BBO, 21 cm). No code substitutes for the observation.

## What this means for "getting them on the table"

Only 3 cards are blocked by code (`fix_kind: code`): `PHY-0002`, `PHY-0003` and nothing
else among the tasks. `ROW-2026-0009` is `data`, not code: its checker clones the repo at
tags `v0.1-rulebook` and `v0.2-rulebook`, the lane totals differ because the `rows/` trees
differ, so offline reproducibility needs those two trees vendored. The remaining 96 are
blocked by a definition the row does not state, a datum that is not in the repository, or
an observation that does not exist yet. Writing more checkers would raise the count only
by inventing verdicts.

## The physics gate

`tools/run_proof.py` takes `--physics <repo-dir>`: it synthesises a card per physics row
that declares both a command and an expected output, runs the command twice in the row's
own checkout, and writes `data/run-proof-physics.json`. `tools/make_feed.py` reads that
file, so a physics card is `ADMISSIBLE` only when an entry exists with `exit_code == 0`
and a matched phrase. Before this gate the physics branch hardcoded
`gaps = ['pinned_command', 'expected_output']` and `state = 'MATERIAL_DEBT'` for every row,
which is why a fully declared row could never leave debt. `PHY-0001` is the first row
through it: `python checker/test_fano_direction.py --pinned-env v01`, 189 grid points,
worst `|h2(p) - h2(1-p)| = 0.0`, two identical runs.

## How the `J` tier is produced

`tools/make_feed.py` reads `data/ratification-report.json` at build time and marks any
card whose row is in class `JUDGEMENT` as `NOT_A_TASK` with an empty `missing[]`, so the
table stops reporting a refusal as missing material. `tools/tier_audit.py` assigns the
same rows `J` / `fix_kind: none` and writes the `task_surface` block
(`cards`, `solvable`, `share`, `excluded`) into `data/admissibility-audit.json`.
No row content was edited to produce this split; the classes were already in the
ratification report and the audit's own blocking text already said these slots must
leave the task surface.
