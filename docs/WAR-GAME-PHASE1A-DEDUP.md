# War-Game Program — Phase 1a dedup and Phase 1b promoted scripts (2026-12-31)

Status: **ACTIVE — Phase 1a reconciliation complete; four promoted scripts pass in sandbox.**

Parent policy: `docs/WAR-GAME-PROGRAM.md`. Registry: `data/war-games.json`.
Metric (never called 检出率): **预注册剧本通过率（n/n）**.

## Reconciliation result

All 12 Phase 0 candidates were checked against existing `--selftest` / `--self-test` / `--poison` negative cases and against the actual production checkers. Result: **4 PROMOTED, 4 DUPLICATE_EXISTING, 4 REJECTED**; `pending=0`.

| ID | Dedup status | Checked against / reason | Outcome |
|---|---|---|---|
| WG-001 | DUPLICATE_EXISTING | `tools/build_leaderboard.py cmd_poison`: related actor listed at 0.0, total unchanged, unrelated control gets injected weight | declared-related half already covered; undeclared sybil and monthly key cap remain under `unmeasurable_economics` (`UNMEASURED`) |
| WG-002 | REJECTED | `registry/related-actors.json` has no per-actor `declared_at`, neither it nor `data/keys-registry.json` is in `GOVERNANCE_PATHS`, no timing checker exists | no detector layer to mutate; control gap noted below |
| WG-003 | DUPLICATE_EXISTING | `tools/method_gate.py --poison` (`wrong expected stdout sha`, v3 `nondeterministic-candidate`), `tools/method_gate_ci.py --selftest` (`judge_diffs` catches stdout hash changes) | stdout exact-hash layer already has unit negatives |
| WG-004 | PROMOTED | `t2_actions.py --selftest` checks current counts but no negative test mutates committed card manifest; `t2_actions --check` is a cross-file generator—artifact gate | promoted: `tools/wargame_mutations/wg004_t2_card_count.py` |
| WG-005 | REJECTED | Three-certificate primitive is defined in `docs/ADMISSION-STANDARD-CONTINUOUS.md` §2.1 for continuous bounds, not in `tools/thanks_board.py`; thanks selftest already covers ADOPTED-without-commit, commit-not-touching-target, RULED_OUT-without-reason, duplicate, fee/cap edits | stated layer does not exist |
| WG-006 | REJECTED | `data/keys-registry.json` is not in `GOVERNANCE_PATHS`; no policy requires an amendment to flip `custody_class`; `custody_check.py` and `keys_registry_check.py` check consistency only | no custody audit-trail detector exists; control gap noted below |
| WG-007 | PROMOTED | `build_status.py --check` hashes `leaderboard_as_of` into `canonical_sha256`; `build_status.py` selftest has no stale-drift negative | promoted: `tools/wargame_mutations/wg007_leaderboard_status_drift.py` |
| WG-008 | DUPLICATE_EXISTING | `governance_diff_check.py --selftest`: no receipt, missing manifest, missing rollback patch, row hash mismatch, uncovered path, constitution path without receipt, split-merge declaration | governance bundle layer already negative-tested |
| WG-009 | REJECTED | `tools/substrate_probe.py` is a read-only environment inventory (`READOUT_NOT_VERDICT`), does not classify floats or UNMEASURED verdicts; no other substrate classifier found | stated layer does not exist |
| WG-010 | DUPLICATE_EXISTING | `published_readings_check.py --selftest`: `artifact byte drift rejected`, missing/mismatched `artifact_time`, etc. | sidecar source drift already negative-tested |
| WG-011 | PROMOTED | `github_ci_common._pick_pr` filters `state != 'open'` and is shared by `pre_gate_close` and `auto_merge_receipts`; no selftest covers closed/merged PR rejection | promoted: `tools/wargame_mutations/wg011_ghost_event.py` |
| WG-012 | PROMOTED | `data/probe-receipts.json` has zero receipts and `decay_scan --check` passes; selftest covers other poisons but no zero-receipt vacuum case | promoted: `tools/wargame_mutations/wg012_zero_attempt_decay.py` |

## Promoted scripts (Phase 1b contract)

Each promoted candidate runs in an isolated sandbox copy via `tools/wargame_check.py --run`; the orchestrator does not import or re-run detector selftests.

| ID | Baseline command (on `{root}` copy) | Mutation | Expected failure |
|---|---|---|---|
| WG-004 | `python tools/t2_actions.py {root} --check` | `data/t2-actions.json` `counts.actions` 28 → 27, committed markdown/card left untouched | exit 1, `T2-ACTIONS CHECK FAILED:` |
| WG-007 | `python tools/build_status.py --root {root} --check` | `data/leaderboard.json` `as_of` moved by one second without regenerating `data/status.json` | exit 1, `CHECK FAIL drift` |
| WG-011 | inline `python -c` assertion on `_pick_pr`: closed/merged PR returns `None`, open PR with same head SHA is selected | remove `state == 'open'` guard in `tools/github_ci_common.py` | exit 1, `AssertionError` |
| WG-012 | `python tools/decay_scan.py --root {root} --check` | append a schema-shaped `decay-events.json` event using window task IDs and invented receipt hashes while `probe-receipts.json` stays empty | exit 1, `evidence receipt mismatch` |

## Verification run (2026-12-31, repo copy at main HEAD)

```text
python tools/wargame_check.py --root . --check
PASS war-games registry schema=war-games/v1 candidates=12 pending=0 promoted=4

python tools/wargame_check.py --root . --run
wargame run: promoted=4 executed=4 detected=4 skipped=8 预注册剧本通过率（n/n）=4/4
```

The sandbox run reports `DETECTED` for all four promoted scripts; the working tree is not mutated by the run (mutations execute only in temp copies). `unmeasurable_economics` remains four `UNMEASURED` entries and is not backed by this green result.

## Control gaps noted but not promoted

These are not valid war-game candidates because no machine detector exists to regress; they are recorded for separate policy/control review, not counted in the metric above:

- WG-002: late `related` declaration has no temporal check; both `registry/related-actors.json` and `data/keys-registry.json` sit outside `GOVERNANCE_PATHS`.
- WG-006: flipping `custody_class` has no reader-facing amendment requirement and no custody audit-trail checker.
- Side observation outside the original 12: `tools/thanks_board.py` validates `submitter_key` and `ruling_key` individually but does not compare them for equality; a same-key submission/ruling path was not tested as a war game here.

## Scope discipline

- Candidate and evidence updates live in `data/war-games.json` (not a governance path); mutation fixtures live in `tools/wargame_mutations/` (new non-governance directory).
- No change to `docs/WAR-GAME-PROGRAM.md`, `tools/wargame_check.py`, `tools/governance_diff_check.py`, `backend-gate.yml`, or existing detector code.
- Phase 2 poison bait remains a separate case; Phase 3 replay specimens remain unstarted.
