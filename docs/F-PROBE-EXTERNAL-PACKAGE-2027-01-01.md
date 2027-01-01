# F1 / F2 / F3 / F6 External Reproduce-or-Break Package (v1, 2027-01-01)

Status: advisory, read-only; no ledger row, credit, rate, task card or board change is requested. This is packaging of four existing probes, not a new mechanism.

## Frozen baseline

- Code/baseline commit: `e4ce60eb7a964761031e03b1d45029217fcc4bf2`
- Machine-readable manifest: `data/f-probe-package.json`
- Manifest SHA-256: `10252597e7006f50347e8a9568f10ba478c51f989e1facba95be1f91c05f4e66`
- Declared scope document: `docs/F-PRIORITY-PROBES.md`
- Runtime: Python 3 (stdlib only), no network at runtime, no writes to the repository.

The package manifest locks the SHA-256 of each probe tool and its baseline inputs. The dispatch message freezes the exact commit to check out. To check the manifest itself after checkout:

```sh
python3 -c "import hashlib; print(hashlib.sha256(open('data/f-probe-package.json','rb').read()).hexdigest())"
```

Expected: `10252597e7006f50347e8a9568f10ba478c51f989e1facba95be1f91c05f4e66`.

## Four one-line commands

Run from the repository root on the frozen commit:

```sh
python3 tools/decay_scan.py --selftest && python3 tools/decay_scan.py --root . --check
python3 tools/thanks_board.py --selftest && python3 tools/thanks_board.py --root . --check
python3 tools/split_merge_audit.py --selftest && python3 tools/split_merge_audit.py --root . --check
python3 tools/finite_decision_table_check.py --selftest && python3 tools/finite_decision_table_check.py --root . --check
```

| Probe | Expected markers | Normalized stdout SHA-256 (CRLF→LF) |
| --- | --- | --- |
| F1 selftest | `PASS decay-scan selftest` | `acd61aec9f8fe6b0ac77066f860d189e1d809bf14f4d7a17fb347082a773c643` |
| F1 check | `PASS decay-scan check` | `146561fc84ebc7ff1b4e407697a6aa209b69fe05b4ea9bb55643a7f73a09c119` |
| F2 selftest | `PASS thanks-board selftest` | `b3682ad8d1b853e1031694a25e307c65779b8eb8c6e1ae541efb621d03d2da6f` |
| F2 check | `PASS thanks-board check` | `2ac47e01752e45f9d8588384c4a67a5fa07ac9f2b4723133a9b4aebf3ed148a7` |
| F3 selftest | `PASS split-merge audit selftest` | `c30296e8010371960978ffc0dd78cd9b1f33cb72a88286cc9728c9fa367ecb3c` |
| F3 check | `PASS split-merge audit check` | `e5254fb91185931dc88fe6daf685643afce516061a45678d175933d9132cde3f` |
| F6 selftest | `PASS finite-decision-table selftest` | `c2fe51e4d6b70355fa347d8fa2860cae25987c84407ada6127edd4cfb1a1f67f` |
| F6 check | `PASS finite-decision-table check` | `5df991f5853b020b5eeee94176cc12d40c88b4e81d48eb2f73fa9595258f2f69` |

Exit code must be 0 for both commands in each line. Normalized stdout digest is a receipt aid; if only the digest differs, report the raw output and mark the difference as environment-only unless a declared marker also fails.

## What counts as a refutation

- `REPRODUCED`: on the frozen commit, all four one-line commands exit 0 and show the declared markers / declared readings.
- `REFUTED`: a minimal reproducible counterexample shows a declared invariant or claim is false. Record its scope separately:
  - `implementation_defect`: tool accepts a poison case, crashes, or silently skips;
  - `claim_boundary_violation`: the stated reading/boundary is wrong even if the code runs.
- `INCONCLUSIVE`: environment cannot run the probe; does not count as either outcome.

Break surfaces are listed per probe in `data/f-probe-package.json`, including: F1 duplicate row/task ids, under-filled window, wall-clock probe field, calendar fallback; F2 unfolded actor+target revisions, format-only fake fiber, `2s-1` claimed unique, `UNDECIDED` coerced to `PASS`; F3 known leaking refinement/coarsening witnesses hidden; F6 wrong support enumeration, float precision, missing three-state outcome, TODO complexity bound.

To attempt a refutation, work in a scratch clone, make the minimal mutation, run the relevant command, and save the diff plus raw output. Do not edit the frozen repository in place.

## Receipt format

Send one receipt per probe (or one block with four entries):

```text
runner:
platform_handle:
independent_operator: true
timestamp_utc:
head_commit:
python_version:
manifest_sha256: 10252597e7006f50347e8a9568f10ba478c51f989e1facba95be1f91c05f4e66
probe: F1|F2|F3|F6
command:
exit_code:
markers_seen: true|false
stdout_sha256_lf:
verdict: REPRODUCED|REFUTED|INCONCLUSIVE
counterexample_scope: none|implementation_defect|claim_boundary_violation
counterexample:
notes:
```

Keep raw output and `git rev-parse HEAD` in the reply. Attribution: the first verified valid receipt is recorded as first proposer; later independent confirmations are recorded separately; unverified receipts remain PENDING. No credit or board change is made by this package.
