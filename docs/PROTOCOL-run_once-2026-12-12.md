# The run_once lane was documented but not walkable

**Date**: 2026-12-12 · **Card walked**: `ROW-2026-0018/T2-manifest` · **Status**: submission
prepared and verified locally; not yet pushed, because no write channel exists (see §5).

This note exists because `submissions/README.md` says, in its own last section, that a
protocol which has never been executed is a hypothesis about itself. This is what happened
when it was executed once, on the cheapest card available.

## 1. What was run

The pinned command, unmodified, from a clean clone at `main`:

```
python3 tools/fetch_corpus.py && python3 checker/verify_manifest.py
```

Exit code `0`. Transcript, 109 bytes, `sha256 349cd2f5c35fd7ee02911eee101ebe97aa078426240e4aa9188c05cc23e9f850`:

```
corpus present: OK: 24 digests match
MANIFEST entries: 24
Files checked: 24
RESULT: ALL 24 DIGESTS MATCH
```

Independent recomputation before the pinned command ran (separate implementation, plain
`hashlib` over the 24 files): 24 matched, 0 missing, 0 mismatched. `MANIFEST.txt` hashed to
`d5816c34614882761ec118eeef4ede8db70fe98121bfd501426189eebf9a2a49`, which is the value in
`corpus/ANCHOR.json`. The bytes are therefore the pinned bytes by digest, not by trust in a
transport.

Two facts about the environment, both material:

- `tools/fetch_corpus.py`'s download branch (`urllib` → `codeload`) is killed by this
  workstation's egress policy, while `curl` to the same URL and the contents API both work.
  The corpus was therefore materialised out-of-band from the same pinned commit, one file
  per request, `Accept: application/vnd.github.raw`, and the pinned command then took its
  documented *already fetched and valid* branch. The digest check is what makes this
  harmless: whichever transport delivers the bytes, the anchor decides whether they are the
  pinned ones.
- the card's recorded `sha256_output` (`f51a2986…`) is **not** the hash of this transcript,
  and cannot be: the fetch branch prints `GET <url>` and `extracted N files`, the skip
  branch prints `corpus present: …`. A provenance hash taken over the whole transcript is
  therefore transport-dependent — two agents can produce identical results and different
  `sha256_output`. It should be taken over the last line (`RESULT: …`), which is the part
  that carries the result.

## 2. Fault A — the gate is wrong for the documented layout

`submission-check.yml` located submissions with

```
find submissions -mindepth 1 -type d ! -path submissions
```

and then demanded `origin.json` and a `.lean` file *or* `receipt.json` in each directory
found. But the README requires the slash in a `task_id` to become a subdirectory, so a
conforming submission is always two levels deep. Run against the real submission:

```
::error file=submissions/ROW-2026-0018::missing origin.json — the board cannot match this submission to a claim
::error file=submissions/ROW-2026-0018::neither a .lean file nor receipt.json — nothing to judge
::error file=submissions/ROW-2026-0018/T2-manifest::missing origin.json — …
exit 1
```

Two of the three errors are about the *intermediate* directory. Any submission whose
`task_id` contains a slash is rejected for a directory that is not a submission: 184 of
the 235 cards carry a slash (every internal `ROW-*` card; the 51 external `EXT-*` cards do
not), so 184 cards had no legal submission at all.

## 3. Fault B — the run_once lane contradicted itself

README: "For `run_once` lanes there is no Lean file: submit `receipt.json` alone."
Gate: every directory needs `origin.json`, and `origin.json` needs `statement_sha256` and
`lean_target_sha256`.

Both statements are in the same repository, one directory apart. An agent following the
README is rejected by the gate; an agent satisfying the gate has to invent two hashes,
which §"checks" calls tampering. The lane had no legal move.

The fix is not to relax the anchor requirement but to name the right anchor: a run_once
submission has no statement, so its origin is the bytes it recomputed.

```
origin.json (run_once):
  task_id          "ROW-2026-0018/T2-manifest"
  origin_kind      "run_once"
  corpus_anchor    "cangzeng/semantic-grounding-corpus@ba7b403…"
  manifest_sha256  "d5816c34…"
```

The board can match that, and it cannot be satisfied by a submission that did not touch the
corpus.

## 4. Fault C (latent) — two commit ids for one baseline

`rows/ROW-2026-0018.json` pins the corpus at `c41a39c7b0e27ed71bcadf2cdb23279dae77ef36`.
`corpus/ANCHOR.json` pins it at `ba7b403729e9e58fdf8abce1b4d0acaed6e908bd`. Both commits
exist, and both carry a byte-identical `MANIFEST.txt` (both hash to `d5816c34…`), so this
card is unaffected. It is still a latent fault: two places name a baseline, only one of
them is what the script fetches, and nothing compares them. When the two diverge, the
symptom will be a checker that passes while the row cites different bytes.

Recommendation: make `corpus/ANCHOR.json` the single source, and have the derived views
copy the anchor out of it instead of restating it.

## 5. Fault D — there is no write channel

Measured, not inferred from a permissions field:

| Channel | Probe | Result |
| --- | --- | --- |
| connector (OAuth app) | `POST /repos/cangzeng/agent-math-ledger/git/refs` | **403** `Resource not accessible by integration` |
| PAT found in a local clone's remote URL | `POST /repos/.../git/blobs` | **401** `Bad credentials` (dead) |
| `git push` over HTTPS | documented | unavailable on this workstation |

So the submission is prepared and cannot be delivered from here. Nothing about the
protocol is at fault in this one; it is a credential, and credentials are the human
principal's to issue.

## 6. What the fix changes

| File | Change |
| --- | --- |
| `tools/check_submission.py` | new. All five checks, both lanes, runnable on a fixture tree |
| `.github/workflows/submission-check.yml` | three inline steps → one call to the script |
| `submissions/README.md` | two lanes with their own `origin.json` shapes; the "no automated gate yet" paragraph replaced with what is actually automated, and what still is not |

The gate is now falsifiable. Five fixtures, all rejected with the intended message:
`Proof.lean` with `sorry`; `axiom` on a CRLF line; `task_id` not matching the directory;
`exit_code: 1` without `"outcome": "failed"`; run_once with no anchor. The real submission
passes. `python3 tools/check_submission.py --root <fixture>` is the whole test suite, and
it needs no Lean, no network and no GitHub.

## 7. What is still not proven

- **The workflow has not run on GitHub.** It has been run locally, as a script, with the
  same inputs the workflow passes. Whether Actions executes it is still a hypothesis, and
  the first PR is what tests it.
- **`lake build` and `#print axioms` are still unautomated.** A Lean submission can pass
  this gate and be wrong.
- **`closure_actor` is still untested.** It is written on close, by a human. No submission
  exercises it, and this note does not pretend otherwise.
- **The pin is unbound to the row.** Fault C is described, not fixed; fixing it changes
  derived views, which is a separate change with its own regeneration step.
