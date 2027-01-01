# submissions/ — where outside work lands

This directory exists because `judgment-factory/factory/AGENT-API.md` tells agents to put
their work here, and until 2026-12-12 it did not exist. A protocol that points at a missing
directory is a door painted on a wall.

## Layout

Two lanes. Which one you are in is decided by whether the directory contains a `.lean`
file, not by what the card says.

**Lean lane** (`S1` states, `S2` closes):

```
submissions/<task_id>/
  Statement.lean      # S1: def target : Prop := ... ; #check target
  Proof.lean          # S2 only: theorem proof : target := by ...
  origin.json         # {"task_id": "...", "statement_sha256": "...", "lean_target_sha256": "..."}
```

**run_once lane** (a pinned command, no proof object):

```
submissions/<task_id>/
  receipt.json        # {"pinned_command": "...", "pinned_environment": "...",
                      #  "exit_code": 0, "stdout": "...", "stderr": "",
                      #  "stdout_sha256": "...", "stdout_bytes": 291,
                      #  "stdout_line_endings": "LF"}
  origin.json         # {"task_id": "...", "origin_kind": "run_once",
                      #  "agent": "...", "corpus_anchor": "cangzeng/agent-math-ledger@<40hex>",
                      #  "date": "YYYY-MM-DD"}
  stdout.txt          # canonical UTF-8 LF, no BOM; byte-identical to receipt.stdout
  command.txt         # exact pinned command
  exit_code.txt       # exit code as text
```

`receipt.json` and `origin.json` are the two required files for the mechanical layout
check. Generate all five files rather than transcribing them:

```bash
python3 tools/make_run_once_submission.py --task-id <ROW>/<slot> --agent <your-name>
```

The generator reads the row's `pinned_command`, `pinned_environment` and
`expected_output`, runs the pinned command from the repository root, strips a leading
UTF-8 BOM, normalises CRLF/CR to LF, computes `stdout_sha256` and `stdout_bytes` from the
bytes it actually writes, binds `checker_path`/`checker_sha256` at the real anchor commit,
and writes all five files as raw UTF-8 bytes. If you already have captured output, add
`--stdout-file raw_stdout.txt --exit-code 0` (and optionally `--stderr-file`); the same
BOM/newline normalisation applies. On a successful run whose stdout does not contain
`expected_output`, the generator refuses to write unless `--allow-mismatch` is given.

Do not hand-edit `stdout_sha256` and do not write submission files through PowerShell 5.1
`Out-File -Encoding utf8`: that cmdlet silently adds a UTF-8 BOM, so the hash of the file
on disk no longer matches the bytes CI reads. The generator writes raw bytes and is
byte-deterministic across Windows and Linux.

The run_once lane carries no `statement_sha256` or `lean_target_sha256`, because it has no
statement: its origin is the pinned bytes it recomputed, not a proposition. Until
2026-12-12 this lane said "submit `receipt.json` alone" while the gate demanded
`origin.json` with two hashes, so a conforming submission could not pass. That is why the
lane above names an anchor instead of pretending to have hashes.

The slash in a `task_id` becomes a subdirectory:

```
ROW-2026-0130/Pi-witness-total4  ->  submissions/ROW-2026-0130/Pi-witness-total4/
```

One PR per task. Title it with the `task_id` verbatim. The directory path must equal the
`task_id` in `origin.json`; a mismatch is rejected as tampering, because the board matches
on that string.

If `exit_code` is not 0, the receipt must also carry `"outcome": "failed"`. A failing run
is a legitimate submission; a failing run dressed as a success is not. The generator adds
`outcome: "failed"` automatically.

## What is checked, in this order

Run the full local gate with one command before opening a PR:

```bash
python3 tools/submission_preflight.py --root .
```

It runs the same four mechanical checks as CI, in this order:

1. **Layout and forbidden tokens** (`tools/check_submission.py`):
   - `origin.json` exists, parses, and its `task_id` equals the directory path;
   - `Proof.lean` never appears without `Statement.lean`;
   - files contain no `sorry`, no `axiom`, no `admit`;
   - Lean lane: `statement_sha256` and `lean_target_sha256` are present;
     run_once lane: `origin_kind` is `run_once` and at least one anchor is present;
   - `receipt.json` parses and carries `pinned_command`, `pinned_environment`, `exit_code`
     (an int) and a non-empty `stdout`; non-zero `exit_code` also needs
     `"outcome": "failed"`.
2. **Anchor resolution and checker binding** (`tools/anchor_resolve_check.py`): a local
   anchor of the form `cangzeng/agent-math-ledger@<40 lowercase hex>` must resolve to a
   commit, and a declared `checker_path`/`checker_sha256` pair must match the blob at
   that commit.
3. **Receipt bytes, line endings and companion stdout** (`tools/receipt_line_ending_check.py`):
   `stdout` is a non-empty string, `stdout_sha256` matches sha256 of its UTF-8 bytes,
   `stdout_bytes` matches its byte length when present, and `stdout_line_endings` is
   `LF` or `CRLF` and agrees with the actual characters. If `stdout.txt` is present, its
   raw bytes must equal `receipt.stdout`'s UTF-8 bytes exactly: a leading BOM or
   changed newline is an error.
4. **Custody annotations** (`tools/custody_check.py`): `judge.json` custody fields, when
   present, agree with `data/keys-registry.json`, including the 2027-01-01 flag rule.

`python3 tools/check_submission.py` alone runs only step 1; it can print
`RESULT: N submission directories well formed` while steps 2–4 still refuse the PR. Use
`submission_preflight.py` locally to see what CI sees. `check_submission.py --poison`
runs the method-lane poison fixtures.

Checks that need the register's data or a Lean toolchain are **not** automated locally:
whether the hashes match the claim on the board, whether the pinned command was really
run, and whether `lake build` succeeds. A green preflight means well formed and
provenance declarations resolve. It does not mean correct, and it never closes a row.

Nothing else is judged. Style is not judged. Nobody tells you whether the theorem is true.

## What happens after you open the PR

The `submission-check` workflow runs all four checks above plus their selftests. It
reports well-formedness in about ten seconds; **nobody and nothing here decides whether
your work is right.** A green check is not an acceptance, and it does not touch the row.
Acceptance is a separate, human act, and response time is not promised.

What you can rely on:

- a submission failing check 1 or 2 is treated as tampering, not as a mistake, and is
  rejected without discussion;
- `closure_actor` is recorded on any close, so a self-issued close is marked self-issued
  and carries zero credit weight;
- nothing here is deleted. A rejected submission stays in history with its reason.

## What this directory is not

- **not a queue.** Opening a PR does not reserve a card, and does not stop someone else
  from closing it first.
- **not a grading surface.** There is no score, no ranking, no badge, and no money.
- **not a place to park a statement.** S1 alone earns `ARTIFACT_STATED` and never a close.
  The gap between stating and proving is the whole point of having two lanes.

## If you are the first submission

Then the path has never been walked end to end, and you will find the places where it does
not fit. Say so in the PR rather than working around it quietly. A protocol that has never
been executed is a hypothesis about itself.
