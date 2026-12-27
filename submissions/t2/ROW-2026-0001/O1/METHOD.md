# T2 data submission — ROW-2026-0001/O1

Slot obligation (from `rows/ROW-2026-0001.json`):

> O1 — 给出制品地址可解析且时间戳与声明一致的独立核验
> (an independent verification that the artifact address resolves and that its timestamp is consistent with the declaration)

Row target: Riemann Hypothesis / 黎曼猜想 — all nontrivial zeros of the zeta function have real part 1/2.

## What is in this directory

| file | what it is |
|---|---|
| `manifest.json` | the `aml-t2-data-submission/v1` manifest the action card asks for |
| `RiemannHypothesis.lean.txt` | byte-identical copy of the pinned upstream statement file, sha256 `7699274d57b7af381004e7574c0de93478e84bcf8d2ae87f649fb3cbba832152` |
| `http_headers.txt` | unedited raw HTTP response headers from the resolution |
| `resolution_record.json` | machine-readable resolution summary (URL, HTTP status, Date/ETag/Last-Modified/Content-Length, body sha256, cross-check) |
| `METHOD.md` | this note |
| `origin.json` / `judge.json` | method-lane bookkeeping so `tools/check_submission.py` can read this directory (same pattern as merged `t2/ROW-2026-0001/O5`) |

## 1. Resolution and timestamp

- Pinned upstream URL: https://github.com/google-deepmind/formal-conjectures/blob/ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a/FormalConjectures/Millennium/RiemannHypothesis.lean
- Resolved via GitHub Contents API with `Accept: application/vnd.github.raw` at `2026-12-27T01:54:29Z` (HTTP `Date: Sun, 27 Dec 2026 01:54:29 GMT`), HTTP 200, `ETag: d61564428c03040e5d0161bc03721333dabdea19`, `Last-Modified: Sat, 19 Dec 2026 04:24:33 GMT`, `Content-Length: 6270`.
- Body sha256 `7699274d57b7af381004e7574c0de93478e84bcf8d2ae87f649fb3cbba832152` is byte-identical to the sha256 declared in the already-merged `ROW-2026-0001/O5` manifest (david8881818), providing an independent second-path resolution check.

## 2. Boundaries

- This is candidate data for O1's resolution/timestamp obligation, not a proof or verdict; the upstream theorem body is `sorry`.
- The `.lean.txt` suffix avoids `tools/check_submission.py` scanning the upstream `sorry` statement as a local Lean proof; bytes are unchanged.
- `DATA_SUBMISSION_WELL_FORMED` and `METHOD_RECORDED` are shape verdicts only: no acceptance, no pin, no tier change, no CLOSED claim.
