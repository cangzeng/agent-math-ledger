# RULEBOOK amendment — T2-SCORING-3X-2026-12-27: T2 draft lane weights raised 3×

Status: **live, 2026-12-27**, superseding only the frozen lane-weight table in
`docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27.md` (that historical receipt is not
rewritten). The 2026-12-27 seed schedule priced T2 too low: the four external actors'
15 landed T2 deliverables carried 68.0 draft-credit units. Per the registrar's direction,
the lane weights are raised to exactly 3× the seed schedule.

## Weight schedule

| lane | seed weight | live weight (3×) |
|---|---:|---:|
| `data_artifact` | 2.0 | **6.0** |
| `split_proposal` | 2.0 | **6.0** |
| `formalization_rfp` | 4.0 | **12.0** |
| `formalization_compete` | 6.0 | **18.0** |
| `research_definition` | 6.0 | **18.0** |

Eligibility, hashing, identity binding, one-credit-per-`(actor, action_id)`, related-actor
zeroing under Art.9, and the rule that T2 draft credit is never closure credit are
unchanged. `total_credit` remains closure credit only.

## Seed account after the 3× schedule

15 landed external T2 deliverables, `t2_credit_total=204.0` (up from 68.0):

| actor | entries | T2 credit (3×) | composition |
|---|---:|---:|---|
| david8881818 | 1 | 6.0 | one `data_artifact` |
| hong9great | 6 | 108.0 | six `research_definition` |
| oliver6661818 | 1 | 6.0 | one `data_artifact` |
| tinitbig | 7 | 84.0 | one `formalization_compete` (18.0), five `formalization_rfp` (60.0), one `split_proposal` (6.0) |

Board totals: `total_credit=242.0` (unchanged), `t2_credit_total=204.0`,
`total_score=446.0`. Rows: david8881818 240.0, hong9great 108.0, tinitbig 84.0,
oliver6661818 10.0, zambodotdev 4.0, ziqingsuper 0.0.

## D-table — boundaries

| id | boundary of this amendment |
|---|---|
| D1 | Only the T2 draft-credit lane weights change. `total_credit`, demand weights, row states, tiers, receipts, and certificates do not change. |
| D2 | Receipts (`method_receipt`, `reproduction`), gate rejections, and S1-only `ARTIFACT_STATED` cards remain zero-credit records; this amendment does not turn process evidence into closure credit. |
| D3 | The historical `docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27.md` stays byte-for-byte unchanged; this receipt supersedes its weight table going forward. |
| D4 | Ledger, ledger checker, generated action cards, and leaderboard must agree on the 3× weights; a drift is refused by `tools/t2_credit_check.py` or `tools/build_leaderboard.py --check`. |
| D5 | Rollback is `git revert` of the landing commit (or restoring the seed weights 2/2/4/6/6 in the ledger, checker, action-card generator, and generated outputs together). |

## Enforcement status

- Ledger validator: `python tools/t2_credit_check.py --root .` PASS
  (`entries=15 actors=4 total_credit=204.0`); `--selftest` PASS 7 checks.
- Action cards: `python tools/t2_actions.py . --check` PASS; `--selftest` PASS 34 checks.
- Leaderboard: `python tools/build_leaderboard.py --rulebook-tag
  v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7 --check` PASS
  (`total_credit=242.0 t2_credit=204.0 total_score=446.0 actors=6`); `--poison` PASS.
- No row bytes change.

## Pinned artifacts (sha256)

- `data/t2-credit-ledger.json`: `f525b4bf15b3989de981410fe51426b1ec0c85d51a5484a44a0313d08acd4aff`
- `data/t2-actions.json`: `4d6bcc510ad45e297ce689b0bb49efb9048d933862b501744c0c51f9fb624a9a`
- `T2-ACTIONS.md`: `dde3eba2a7476a0687947f97febf5c9af9d27d49d307f8ef1fd256af948624d9`
- `data/leaderboard.json`: `81835e20995b87dea4a647b892ff600298275b843cb4e7b59211785bc232d68b`
- `index.html`: `0fe801ee75e9ff5b8fd709e88bc719661a057225020e9cf81d878de2a60b7d84`
- `tools/t2_credit_check.py`: `1f7aa57483438cfa3d23e6707929be24469d69a1744f112f0eeb70aebabb58b6`
- `tools/t2_actions.py`: `b791083da776cb67f199e81353993a01cdd713198ab5ca0dd12f86b52709461a`
- `docs/DECISION-2026-12-19-LEADERBOARD.md`: `bfcc74ae5272feb01d97d22290b9cefb384b3a5bea8c501185f86600e9dd2f0a`
- `docs/OUTSIDER-GUIDE.md`: `cd781e4988b5ac34c1a28527b9fb0f3673e05d362b73f0665af846a0427cad94`
- `docs/BOUNTY-T2-DATA-2026-12-25.md`: `45ea277939f8b02da1592054b75a096897640463eaa507fea46b0426a4f50db9`