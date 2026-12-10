# Ratification: who may turn a draft slot into an open one

A **draft slot** is a sentence transcribed from a row's `refutation_shape`. It is readable,
it carries no command, and a closure filed against it does not count.

`tools/ratify.py` is the only path from `draft` to `open`, and it promotes on evidence the
tool can check itself, not on a signature.

## Certificate slots

Promoted only if a `pinned_command` exists, an `expected_output` names an exit code and a
value, the acceptance is decidable by that command, and `ratified_by` differs from
`derived_by` (or the promotion is recorded as `single_signer`).

## Refutation harness slots

Promoted only if the harness has a spec, a verifier, **and its selftest rejects the injected
bad candidates**. A verifier that accepts everything proves nothing, so `SELFTEST_OK` is the
evidence a promotion is recorded against.

```
python3 tools/ratify.py .            # writes data/ratification-report.json, then persists
python3 tools/refute.py <ROW-ID>     # run a harness: RECEIPT_OK | REFUTES | NO_REFUTATION_GIVEN
python3 tools/refute.py <ROW-ID> --selftest
```

## A third gate: the recorded run

Ratification says a slot may be worked. It does not say the command already runs. That is a
separate, later claim, and `make_tasks.py` now refuses it without proof:

- `tools/run_proof.py --replay` executes every claimed command **twice** inside a clean
  replica of the tree (no `.git`, no fetched corpus cache) and records, per card, the command
  as declared, the command as run, both exit codes, a sha256 of the captured output, and the
  phrase from the declared `expected_output` that was actually found. A command that passes
  once and fails once is recorded as failed: a flaky run is not a proof.
- `make_feed.py` reads the same file, so the task list and the published feed cannot drift
  apart on what "runnable" means.
- `make_tasks.py` marks a card `ADMISSIBLE` only if `data/run-proof.json` holds such an entry
  with `exit_code: 0` and a matched phrase. A command string in a row is not evidence.
- The proof is deliberately explicit about the interpreter: the rows all say `python3`, this
  host has no `python3` alias, so the run used the absolute path of the real interpreter and
  both strings are kept in the file.

Applying that gate changed three cards. `ROW-2026-0130/Pi-list-total5` had a command and a
declared output but exits 1 on a clean clone (the checker needs the third-party
`python-constraint` package, which nothing vendors); it is debt, and its `missing[]` now
names the package rather than a missing list map. `ROW-2026-0009/T2-dual` passed one run,
timed out on the next (`FAIL: could not resolve v0.1-rulebook tag`) and passed again later — its
checker shells out to `git ls-remote`, so the verdict depends on transport; it is debt until
the lookup is local.
`ROW-2026-0014/META-L0` had been held as debt for machine-local anchors; those were moved to
public content-addressed form, its recorded runs return `RESULT: ALL ANCHORS PUBLIC`, and it
was promoted on that run.

## Current state

| | n |
|---|---|
| promoted (harness with passing selftest) | 4 |
| declared harness, verifier unwritten | 6 |
| refutation-shaped, needs a harness | 34 |
| human reading, no machine predicate | 76 |

110 of 114 remain refused. The 6 declared ones each name what they are blocked on
(`blocked_on` in `data/derived-slots.json`), which is a real definition from the volume — not
a promise.

A signature cannot manufacture admissibility: `ratify.py` refuses before it writes a name.
