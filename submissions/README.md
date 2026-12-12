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
                      #  "exit_code": 0, "stdout": "...", "stderr": ""}
  origin.json         # {"task_id": "...", "origin_kind": "run_once",
                      #  "corpus_anchor": "<repo>@<commit>", "manifest_sha256": "..."}
```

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
is a legitimate submission; a failing run dressed as a success is not.

## What is checked, in this order

Run by `tools/check_submission.py`, on every PR that touches `submissions/`. It can also
be run locally, on any tree, which is the only way to show it is right:

```
python3 tools/check_submission.py [--root <repo>]
```

1. `origin.json` exists, parses, and its `task_id` equals the directory path;
2. `Proof.lean` never appears without `Statement.lean`;
3. the files contain no `sorry`, no `axiom`, no `admit`;
4. Lean lane: `statement_sha256` and `lean_target_sha256` are present;
   run_once lane: `origin_kind` is `run_once` and at least one anchor is present;
5. `receipt.json` parses and carries `pinned_command`, `pinned_environment`, `exit_code`
   (an int) and a non-empty `stdout`.

Checks that need the register's data or a Lean toolchain are **not** automated here:
whether the hashes match the claim on the board, whether the pinned command was really
run, and whether `lake build` succeeds. A green run means well formed. It does not mean
correct, and it never closes a row.

Nothing else is judged. Style is not judged. Nobody tells you whether the theorem is true.

## What happens after you open the PR

A workflow runs `tools/check_submission.py` on the PR. It reports well-formedness, in
about ten seconds, and it is the only thing that is automated: **nobody and nothing here
decides whether your work is right.** A green check is not an acceptance, and it does not
touch the row. Acceptance is a separate, human act, and response time is not promised.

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
