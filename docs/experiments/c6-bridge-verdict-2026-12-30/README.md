# C6 bridge verdict baseline archive (2026-12-30)

This directory is a frozen, non-settling archive of the C6 bridge-verdict
pre-registration, fail-closed executor, result, and revision evidence. It adds
no credit, row state, threshold, or governance-path change.

## Frozen result

| field | value |
|---|---|
| repository snapshot | `cangzeng/agent-math-ledger @ 8b7754f13c5ba9e9387293093972c3e745fa5e54` |
| observation window | `2026-11-28` .. `2026-12-29` (`date_basis: UTC`) |
| prereg SHA-256 | `90edc8a5332f512272726311c52a70df2b2efe04dda867c45a7426aba1f58f41` |
| verdict | `SPECIMEN_NOT_IN_SCENARIO` |
| reason | `humdep` false: channel `ch1` (public fork/export) does not require an H action |
| `n_pos` | `0` |
| `g` / `v_h` totals | `120` / `207` (`v_h` = 188 registrar merges + 19 registrar closes with verdict comment) |
| eligible / rising day-pairs | `12` / `5` |
| `b` | `3` throughout (no registered channel-loss events) |

`SPECIMEN_NOT_IN_SCENARIO` is a valid result of this pre-registration. It is
neither `L_ALIVE` nor `L_DEAD`; it records that the public repository has a
fork/export exit channel that does not pass through H.

## Files

| file | role |
|---|---|
| `C6_bridge_verdict_formula_v2.docx` | formula text with the independence precondition and H/registrar distinction added |
| `C6_prereg_package.md` | pre-registration template and fixed field/machine rules |
| `bridge_C6_verdict.py` | stdlib-only fail-closed executor (includes `--selftest` and `--poison`) |
| `prereg.json` | frozen pre-registration used for this run |
| `prereg.sha256` | SHA-256 of `prereg.json` |
| `C6_verdict_result.json` | full result: daily table, pair table, closed-unmerged audit |
| `verdict_out_stdout.txt` | stdout of the pre-registered run |
| `selftest_poison_log.txt` | `SELFTEST OK (10/10)` and `POISON OK (13/13)` |
| `C6_execution_record_2026-12-30.md` | execution record, parameter basis, and boundary findings |

## Use boundary

- This archive pins one commit and one UTC observation window. It is not a
  general theorem about CANGZENG, later commits, or other bridge sentences.
- At the pinned commit the documented branch-protection rule has
  `required_approving_review_count = 0` and the tree has no `CODEOWNERS`, so
  `h_roster` is recorded as `[]`. Direct REST branch-protection read returned
  HTTP 403 with the available PAT; the archive does not claim that API read.
- No independent offline repository copy was verified. The `ch1`/`ch2`
  independence premise is recorded as `ASSUMED_NOT_VERIFIED`; it is not
  upgraded to a proved fact.
- `r_rate=0.25`, `tau_days=14`, and channel deltas `1/2/1` are pre-registered
  assumptions, not measured estimates. There are no channel-loss events, so the
  `kill` branch is not exercised.
- The archive is immutable after merge. Any corrected H definition, offline-copy
  verification, or new bridge test requires a new pre-registration and a new
  archive; this result is not amended post hoc.