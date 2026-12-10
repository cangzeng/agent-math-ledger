# Admissibility tiers

`on-the-table.csv` now carries an eighth column, `tier`. It is computed by
`tools/tier_audit.py` into `data/admissibility-audit.json`, and `tools/feed_check.py`
stamps it when it rewrites the table. No card's own `state` was edited: the tier is
an audit layer over the existing states, so the old numbers stay readable.

## The five tiers

| tier | meaning | how it is decided |
|---|---|---|
| `T0` | a clean clone runs the pinned command twice and exits 0 both times with the declared output | `data/run-proof.json` (math) or `data/run-proof-physics.json` (physics), `run_proof.py --replay` |
| `T1` | a command and a declared output exist, the run fails | proof record present, verdict fail |
| `T2` | the obligation is stated, no runnable command and no declared output exist | no `pinned_command` in the slot |
| `T3` | no fixed command can decide it, or it waits on data that does not exist yet | the slot itself says so |
| `CLOSED` | closed, outside the solvable denominator | `certificate_status.state` |

Tiers are aggregate per row the way `best_state` is: a row takes its best card's tier.
The card-level truth is in `data/admissibility-audit.json`.

## Counts on 2026-12-10 (191 cards)

- `T0` 15, `T1` 2, `T2` 14, `T3` 159, `CLOSED` 1. Solvable share 15/191 = 7.9%.
- By what blocks them: `none` 56, `definition` 89, `data` 35, `external` 8, `code` 3.

The 177 cards that are not `T0` are not one bucket. They are:

1. **110 refused derived slots.** 76 are judgement slots; the ratification policy
   already records that no fixed command decides them, so a command would be a
   manufactured verdict, not a task. 34 are refutation slots: 4 promoted with a
   harness, 6 blocked on a definition the row does not state, 24 with a prose
   `refutation_shape` and no candidate space.
2. **12 slots with no command at all.** Read one and the reason is visible: they ask
   for a certificate nobody has produced (`P=NP` or its negation, a totalling
   derivation, a formalisation hash, a reproducible verifier). The missing command is
   a symptom; the missing artifact is the disease.
3. **2 slots whose command exists and fails.** `ROW-2026-0130/Pi-list-total5` needs
   `data/ROW-2026-0130-listmap.json`, which is not in the repository (the
   `python-constraint` dependency is only the second blocker). `ROW-2026-0009/T2-dual`
   resolves a git tag over the network, so its verdict rides on transport.
4. **44 physics rows.** 41 of them state in the row itself that no frozen command
   exists (open problem or inventory registration). 3 name a `checker.test_*` module:
   `PHY-0001` now has one (`checker/test_fano_direction.py`, 189 grid points, worst
   |h2(p) - h2(1-p)| = 0.0, two identical runs) and is `T0`; `PHY-0002` and `PHY-0003`
   are `T2` because the row does not define the grid or the two implementations they
   ask to compare.
5. **8 falsification rows.** Their probe is a future public data release
   (CMB-S4/LiteBIRD, LISA/BBO, 21 cm). No code substitutes for the observation.

## What this means for "getting them on the table"

Only 3 cards are blocked by code (`fix_kind: code`): the two remaining physics test
modules and nothing else. `ROW-2026-0009` is `data`, not code: its checker clones the
repo at tags `v0.1-rulebook` and `v0.2-rulebook`, and the lane totals differ because
the `rows/` trees differ, so offline reproducibility needs those two trees vendored.
The other 172 are blocked by a definition that the row does not state, a datum that is
not in the repository, or an observation that does not exist yet. Writing more
checkers would raise the count only by inventing verdicts.

## The physics gate

`tools/run_proof.py` takes `--physics <repo-dir>`: it synthesises a card per physics
row that declares both a command and an expected output, runs the command twice in the
row's own checkout, and writes `data/run-proof-physics.json`. `tools/make_feed.py`
reads that file, so a physics card is `ADMISSIBLE` only when an entry exists with
`exit_code == 0` and a matched phrase. Before this gate the physics branch hardcoded
`gaps = ['pinned_command', 'expected_output']` and `state = 'MATERIAL_DEBT'` for every
row, which is why a fully declared row could never leave debt.
