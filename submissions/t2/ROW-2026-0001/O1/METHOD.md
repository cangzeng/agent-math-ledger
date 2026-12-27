# T2 data submission — ROW-2026-0001/O1

Slot obligation (from `rows/ROW-2026-0001.json`):

> O1 — 给出制品地址可解析且时间戳与声明一致的独立核验
> (an independently verified artifact address: the address must resolve, and its
> timestamp must agree with what the submission declares)

Row target: the Riemann Hypothesis / 黎曼猜想 —
`ζ 的全部非平凡零点位于 Re(s)=1/2`.

## What is in this directory

| file | what it is |
|---|---|
| `manifest.json` | the `aml-t2-data-submission/v1` manifest the action card asks for |
| `zeros1.txt` | byte-identical copy of the artifact, 1,800,000 bytes, sha256 `3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632` |
| `http-headers.txt` | the raw HTTP response headers of both captures, verbatim |
| `METHOD.md` | this note |
| `origin.json` / `judge.json` | method-lane bookkeeping so `tools/check_submission.py` can read this directory at all (see section 4) |

## 1. The artifact

- Author page: https://www-users.cse.umn.edu/~odlyzko/zeta_tables/
- File: `zeros1` — the first 100000 nontrivial zeros of the Riemann zeta function,
  one imaginary part per line, `Im(rho_n)` in increasing order of `n`.
- Retrieved: 2026-12-27, twice, eleven seconds apart.
- Server headers on both captures: `HTTP/1.1 200 OK`,
  `Last-Modified: Wed, 18 Mar 1998 11:30:55 GMT`,
  `ETag: "1b7740-329a6a5e9b9c0"`, `Content-Length: 1800000`.

Both captures are byte-identical:
`3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632`, 1,800,000 bytes.
The first five lines are `14.134725142`, `21.022039639`, `25.010857580`,
`30.424876126`, `32.935061588` — the standard opening zeros, which anyone can
check against any table of ζ zeros.

## 2. How the O1 obligation is met, in three separable pieces

The obligation is not "prove RH". It is "the address resolves, and the timestamp
agrees with the declaration". That decomposes cleanly:

1. **The address resolves.** `curl -sI` on the URL returned `HTTP/1.1 200 OK`
   with `Content-Length: 1800000`. This is in `http-headers.txt`, not asserted
   in prose.
2. **The timestamp agrees.** The declaration says `retrieved_at`
   2026-12-27T01:30:11Z; the server's own `Date` on that capture reads
   `Sun, 27 Dec 2026 01:30:11 GMT`. The two agree to the second. The artifact's
   own dating, `Last-Modified: 1998-03-18`, is a separate fact and is recorded
   as such rather than conflated with the retrieval time.
3. **The verification is independent.** The point of a second capture is that it
   does not reuse the first one's bytes: a fresh request eleven seconds later
   returned the same 1,800,000 bytes and the same sha256. A reader who trusts
   neither capture can fetch the URL a third time and compare against the hash
   printed here.

## 3. What this submission does not do

- It does not prove, disprove, or advance the Riemann Hypothesis. A table of
  imaginary parts is consistent with `Re(s)=1/2` and establishes nothing about it.
- It does not claim the card is T0, T1, accepted, or CLOSED. It claims that one
  obligation — address resolvable, timestamp agreeing — now has evidence behind
  it that a third party can re-run.
- It does not edit `expected_output`, `rows/`, `tasks.json`, `feed/`,
  `data/admissibility-audit.json`, `data/formalization-pins.json`, or
  `leaderboard.json`.

## 4. Why the method-lane files exist

`tools/check_submission.py` walks every directory under `submissions/` that
contains files and demands that each one be a well-formed submission with
receipt or method-lane bookkeeping. A `submissions/t2/` directory that carries
only `manifest.json` is reported as "nothing to judge". The `origin.json` +
`judge.json` pair here is the minimum that lets the mechanical scan read this
directory without pretending that anything was judged; `judge.json` records
`METHOD_RECORDED` and `closure_allowed: false`.

Shape check only. `DATA_SUBMISSION_WELL_FORMED` is not acceptance, not a
receipt, and not a tier change; the registrar reviews the evidence.
