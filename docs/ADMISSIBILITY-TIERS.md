# Admissibility tiers

`on-the-table.csv` carries an eighth column, `tier`. It is computed by
`tools/tier_audit.py` into `data/admissibility-audit.json`, and `tools/feed_check.py`
stamps it when it rewrites the table. The tier is an audit layer over the card
`state`, not a replacement for it: a card's `state` still says what an agent may do
with it, the tier says whether the thing is a task at all.

## The six tiers

> Claim ceilings are defined per slot card in
> [`docs/CLAIM-CEILING.md`](CLAIM-CEILING.md); a tier is not a ceiling
> (T0 can be `CALIBRATION_ONLY` or `WITNESS_REQUIRED`).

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

- `T0` 16, `T1` 2, `T2` 14, `T3` 82, `CLOSED` 1, `J` 76.
- By what blocks them: `none` 133, `code` 4, `data` 5, `definition` 41, `external` 8.
- **Task surface 114 cards**, solvable 16, so **16/114 = 14.0%**.
- Counting all 191, 16/191 = 8.4% — the lower number is the one to quote if judgement
  slots are treated as tasks, and they are not.

Per register: math 139 cards (`T0` 15, `T1` 2, `T2` 12, `T3` 34, `CLOSED` 1, `J` 76);
physics 44 (`T0` 1, `T2` 2, `T3` 41); falsification 8 (`T3` 8).

Rows: 185, of which 109 are task rows and 76 are judgement rows. States:
`ADMISSIBLE` 16, `MATERIAL_DEBT` 84, `NOT_A_TASK` 76, `AWAITING_DATA` 8, `CLOSED` 1.
16/109 = 14.7% of rows.

## The 98 task cards that are not `T0`

1. **14 `T2`.** 12 slots with no command at all: they ask for a certificate nobody has
   produced (`P=NP` or its negation, a totalling derivation, a formalisation hash, a
   reproducible verifier). The missing command is a symptom; the missing artifact is the
   disease. 2 are physics rows (`PHY-0002`, `PHY-0003`) whose command names a test module
   that does not exist and whose input is undefined.
2. **2 `T1`.** `ROW-2026-0130/Pi-list-total5` imports `python-constraint`, which its slot
   declares in `pinned_environment` but which is not vendored, so a clone with the stdlib
   only exits 1 at the import. Its input is fine: `data/ROW-2026-0130-listmap.json` **is** in
   the repository and byte-identical to HEAD (2877 bytes at `d348c13`) — the earlier note
   that the assignment was missing was wrong. With the package installed on this host the
   checker exits 0 and prints `RESULT: EXHAUSTED no-witness (chi''_ell = 5 confirmed)`, which
   is the declared reading; it stays out of `T0` only because the dependency is not shipped.
   `ROW-2026-0009/T2-dual` resolves a git tag over the network: it exited 0 twice earlier
   today and failed once with `could not resolve v0.1-rulebook tag`, so its green is a
   property of the transport, not of the card.
3. **33 `T3` refutation rows, split by what is missing.** 5 name a candidate space
   (`ROW-2026-0025`, `0029`, `0135`, `0139`, `0149`) but the construction or
   recomputation rule lives in an external volume (D:OP-2, D Ch.2/App.A-E, C 8.1/8.2,
   D 7.2, E 6) and not in the repository, so `fix_kind: data`. The other 28 carry only a
   one-sentence acceptance ("a proof that…", "a counterexample where…") with no candidate
   space at all: there is nothing a verifier could recompute, so `fix_kind: definition`.
   Four other refutation rows are already `T0` because a harness exists for them
   (`ROW-2026-0128`, `0091`, `0134`, `0148`).
4. **40 physics `T3`.** 40 state in the row itself that no frozen command exists (open
   problem or inventory registration). 1 has a command form the audit does not recognise.
5. **8 falsification `T3`.** Their probe is a future public data release
   (CMB-S4/LiteBIRD, LISA/BBO, 21 cm). No code substitutes for the observation.

## What this means for "getting them on the table"

Four cards are blocked by code (`fix_kind: code`): `PHY-0002`, `PHY-0003`,
`ROW-2026-0009/T2-dual` and `ROW-2026-0130/Pi-list-total5`. The last two are each one small
piece of engineering away from `T0`, and both are honest as `T1` until it is done: 0009 needs
the `v0.1-rulebook` and `v0.2-rulebook` trees vendored so the checker stops resolving tags
over the network, and 0130 needs its declared CSP dependency shipped (or its checker rewritten
against the stdlib) so a clone without site-packages can run it. The other 94 are blocked by a
definition the row does not state (41), a datum that is not in the repository (5), an
observation that does not exist yet (8), or the row's own statement that no frozen command
exists (40) — the last group is a scope declaration, not a defect. Writing more checkers would
raise the count only by inventing verdicts.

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

## The first harness built from an external volume

`ROW-2026-0024` sat at `data` because its slot needs the three-dot constraint matrix and
the row never states it. Constraint Failure Boundary D states it in Chapter 7
(`x_{i,j} + x_{i+1,j} + x_{i,j+1} = 0` on `Z_N x Z_N` over GF(2)) together with its
registered reading at `N = 15`: rank 211, dimension 14, binary rank 2 for `a = 1..7`,
ternary functional vanishing at `a in {1, 2, 4}`. With that in hand the harness is
`harness/ROW-2026-0024/{spec.json, verify.py}` plus one control candidate and one
selftest candidate; `tools/refute.py ROW-2026-0024` returns
`RECEIPT_OK control-n15 rank=211 dim=14 binary_rank2=7 ternary_vanish=[1, 2, 4] at N=15`,
and `--selftest` rejects a candidate that asserts rank 210. `tools/three_dot.py`
recomputes the same numbers standalone and refutes a wrong rule.

What it does not decide: the row's `orbit decomposition` and `factor tables` are defined
in no text the verifier can read, so they are refused rather than guessed, and are listed
in the card's `missing[]`. Running the same rule at the row's larger tori is cheap and
informative — `python tools/three_dot.py --scan` prints all of the following in about a second:

| N | vars | rank | dim | binary rows of 7 | ternary vanishes at a≤7 |
|---:|---:|---:|---:|---:|---|
| 3 | 9 | 7 | 2 | 5 | 1, 2 |
| 6 | 36 | 32 | 4 | 6 | 1, 2, 4 |
| 9 | 81 | 79 | 2 | 5 | 1, 2, 4, 5, 7 |
| 12 | 144 | 136 | 8 | 7 | 1, 2, 4 |
| 15 | 225 | 211 | 14 | 7 | 1, 2, 4 |
| 18 | 324 | 320 | 4 | 6 | 1, 2, 4, 7 |
| 21 | 441 | 433 | 8 | 7 | 1, 2, 4 |
| 27 | 729 | 727 | 2 | 5 | 1, 2, 4, 5, 7 |
| 45 | 2025 | 2011 | 14 | 7 | 1, 2, 4 |
| 63 | 3969 | 3907 | 62 | 7 | 1, 2, 4 |
| 65 | 4225 | 4225 | **0** | 0 | 1–7 (all) |
| 81 | 6561 | 6559 | 2 | 5 | 1, 2, 4, 5, 7 |
| 91 | 8281 | 8275 | 6 | 6 | 1, 2, 4 |
| 99 | 9801 | 9799 | 2 | 5 | 1, 2, 4, 5, 7 |
| 105 | 11025 | 11005 | 20 | 7 | 1, 2, 4 |
| 117 | 13689 | 13687 | 2 | 5 | 1, 2, 4, 5, 7 |
| 127 | 16129 | 16003 | 126 | 7 | 1, 2, 4 |

Two facts worth keeping. `N = 65` is the one degenerate case: rank equals the number of
variables, the kernel is a single point, so binary rank is 0 and every functional vanishes —
trivially, not structurally. It is **not** because 65 is not a multiple of 3: 91 (dim 6) and
127 (dim 126) are not multiples of 3 either. Second, the ternary functional vanishes at every
power of two below `N` on every torus tried (1, 2, 4, 8, 16, 32, 64), which is what
`(1+x+y)^{2^k} = 1+x^{2^k}+y^{2^k}` predicts. Beyond the powers of two I can claim no pattern:
5 and 7 vanish at 9, 27, 81, 99, 117 but not at 18, 45, 63, 91, 105 or 127, and neither
`3 | N` nor `9 | N` sorts those cases. So the registered set `{1,2,4}` describes `N = 15`
among `a ≤ 7` and does not transplant to the other five tori. Characterising that dependence
is open work, not a missing receipt.

## What one green run proves, and what it does not

`T0` is a statement about a **run**, not about a card's closability. On 2026-12-10
`ROW-2026-0009/T2-dual` exited 0 with its declared phrase on two consecutive replays at
about 13:55 local, and exited 1 ninety minutes later with `could not resolve v0.1-rulebook
tag` — same card, same command, same host. The variable was the transport.

So a green run establishes exactly this: *this command, on this tree, with this network
reachability and this set of installed packages, produced the declared output twice*. It does
not establish that a fresh agent with a clone will reproduce it. Where success depends on
something outside the clone — a remote ref, a `site-packages` import, a clock, a CDN — the
card is `T1` with `fix_kind: code` no matter how many times it has gone green here, and the
fix is to remove the dependency (vendor the tag trees, ship or replace the package), never to
record one more green.

Two corollaries for counting. **Count `T0` from the last replay, not the best one**: 0009's
line went green twice on 2026-12-10 and the count did not move, because the count is not a
high-water mark. **Never quote a `RAW` file as live state without its `generated_at`**: a
`raw.githubusercontent.com` read can be a cached snapshot of an older commit, and a
`blocked_reason` copied from such a read describes a past build, not the card. On 2026-12-10
both mistakes were made from this seat and both were caught by recomputation.

## The row-state trap

`feed/on-the-table.csv` reports one state per **row**, taken from the best card on that row.
`ROW-2026-0130` therefore reads `ADMISSIBLE` / `T0` while one of its two cards,
`Pi-list-total5`, is `T1`; only `Pi-witness-total4` is closed. A row state answers "is there
anything here an agent can run", not "is every card on this row runnable". For the second
question read the `card_ids` column and then the card in `feed/agent-math.json`.

## Replaying the declared commands on Windows

Three cards declare `python3 tools/fetch_corpus.py && python3 checker/...`. `cmd.exe` has
no `&&`, so a literal replay exits 1 with "not recognized as an internal or external
command" and the card would be demoted for a shell difference, not for its mathematics.
`tools/run_proof.py` now runs such a chain step by step, stopping at the first non-zero
exit, and records `chain_note` on the entry. After that fix all 15 math cards at `T0` pass
and the two `T1` rows are `ROW-2026-0009/T2-dual` (remote tag resolution) and
`ROW-2026-0130/Pi-list-total5` (unvendored `python-constraint`).

## Residual codes: engineering debt vs principle boundary

Every `MATERIAL_DEBT` card carries exactly one `residual_code` from
`registry/residue-taxonomy.json`; free text is never accepted as a code. Until 2026-12-14
all six codes were **engineering** shapes — each carried a remedy that names an action
(build the spec, ingest the volume, pin the tag, add a pinned command). A principle
boundary had nowhere to go and was therefore written into `NO_DEFINITION`, whose meaning is
"not written down yet": a scheduling statement about an impossibility. RULEBOOK Art.19.3
forbids exactly that.

Three codes now exist for it:

| code | position | class | remedy |
|---|---|---|---|
| `NO_DECIDER` | no decision procedure exists | `principle` | `null` |
| `NO_META_RESOURCE` | needs resources beyond the system's own proving power | `principle` | `null` |
| `NO_EXPRESSION` | not definable inside the system | `principle` | `null` |

The discriminant is the pair (`class`, `remedy`): six codes write an action, these three
write `null`. Writing `principle` is a declaration that this is **not** a scheduling
problem, so it may not be done by a classifier. `tools/residual_code.py` returns `None`
even for text that says "undecidable" in plain words: the machine cannot tell "cannot be
decided" from "not decided yet", and the self-test asserts that no text reaches these codes
(`--self-test`, 3 of its 13 cases are this leak check).

The only door is `registry/principle-residuals.json`, one override per card with a written
`basis` (the theorem number or the impossibility statement). It is fail-closed on: unknown
`card_id`, a code that is not a principle code, an empty `basis`, or a principle card that
still carries a remedy. Revoking keeps the entry and flips `status` to `revoked`.

Reading on 2026-12-14: of the 77 cards then sitting in `NO_DEFINITION`, **0 were promoted**.
All 77 state a missing artifact or a missing command; none asserts impossibility. One of
them is the tempting case — "give a decisive proof certificate for P=NP or P≠NP" — and it
stays `NO_DEFINITION`: an open problem is not an undecidable one, it has a decision
procedure, just not one within reach. See `docs/FINDING-2026-12-14-PRINCIPLE-RECLASS.md`.
