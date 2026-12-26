# RULEBOOK AMENDMENT — Dual-hash method receipts with pinned canon (2026-12-26)

Status: **live supplement, 2026-12-26.** This amendment does not edit
`docs/CHANNEL-CONSTITUTION.md`, any row byte, or any grandfathered receipt.

## 0. Decision points

| # | Decision | Value |
|---|---|---|
| D1 | `normalization-event` (raw mismatch, canon match) | **pass-with-flag**; `stdout_match_class=normalization-event` is written into `judge.json`, not only a sidecar |
| D2 | Legacy receipts without raw fields | **legacy-by-schema**: only v1/v2 receipts are grandfathered; a v3 receipt missing any field is a schema error, not legacy |
| D3 | Canon versioning | **one immutable file per version**; new rule = new file + new `canon_id`; old file is never edited |
| D4 | Relationship to the in-flight CI work | independent PR/commit; touches `backend-gate.yml` only at an appended step to avoid churn |

## 1. What changes

A new method-receipt schema, `aml-method-receipt/v3`, is required for new method
submissions. It keeps the existing v2 fields and adds:

```json
"expected_stdout_raw_sha256":  "<sha256 of exact stdout bytes, no decode/normalize/strip>",
"expected_stdout_canon_sha256":"<sha256 of canon-normalized stdout bytes>",
"canon_id": "canon-lf-v1",
"canon_code_sha256": "<sha256 of tools/canons/canon_lf_v1.py exact bytes>"
```

The existing `expected_stdout_sha256` remains required as a compatibility alias
and must equal `expected_stdout_canon_sha256`; a mismatch is a schema error.

`judge.json` written by v3 adds `stdout_raw_sha256`, `stdout_canon_sha256`,
`canon_id`, `canon_code_sha256`, and `stdout_match_class`. The existing
`stdout_sha256` stays as the canonical alias for older consumers.
`tools/record_method_receipts.py` copies `stdout_match_class` (and a
`pass-with-flag` note for `normalization-event`) into the external-receipts
entry, so the flag is counted in the receipt ledger rather than only in a
sidecar.

## 2. Canon definition and registry

`tools/canons/canon_lf_v1.py` is the immutable implementation of `canon-lf-v1`:

- input and output are **bytes**, never decoded Unicode;
- `b"\r\n"` → `b"\n"`; remaining `b"\r"` → `b"\n"`; all other bytes unchanged;
- BOM and trailing newlines are preserved (a BOM difference is raw drift, not a
  normalization event);
- `code_sha256()` hashes the file's exact bytes.

`tools/canons/registry.json` (`aml-canons/v1`) pins
`canon_id -> file -> code_sha256`. `tools/canons_check.py` recomputes the file
hash, loads the module, checks `CANON_ID`, and compares the declared
`canon_code_sha256` before the gate ever runs the pinned command. The repository
uses `.gitattributes` `* -text`, so checked-out canon bytes are not line-ending
converted; any byte edit changes the hash and is refused.

A canon change requires a new file (for example `canon_lf_v2.py`) and a new
`canon_id`; the old file stays untouched as the reference for old receipts.

## 3. Gate classification

After running `pinned_command`, capture stdout as raw bytes and compute:

```text
raw   = sha256(stdout_bytes)
canon = sha256(canon_lf_v1.normalize(stdout_bytes))

raw == declared_raw and canon == declared_canon   -> PASS, stdout_match_class=exact
canon == declared_canon and raw != declared_raw   -> PASS WITH FLAG, normalization-event
raw == declared_raw and canon != declared_canon   -> FAIL, canon-drift
raw != declared_raw and canon != declared_canon   -> FAIL, nondeterministic-candidate
```

`normalization-event` only covers differences removed by the pinned canon
(newline bytes under `canon-lf-v1`); content differences remain failures. v1/v2
receipts keep the old single-hash path read-only; the PR gate requires v3 for
new submissions.

## 4. Scope and non-changes

- Covered now: `tools/method_gate.py`, `tools/method_gate_ci.py`,
  `tools/record_method_receipts.py` (carry `stdout_match_class` into the ledger
  entry), `tools/checkpoint_pricing.py` (accept v3 checkpoint blocks),
  `tools/canons/`, `tools/canons_check.py`, CI step 25, and the docs named
  below.
- Not changed: row bytes, leaderboard totals, closure credit (still zero for
  method receipts), `docs/CHANNEL-CONSTITUTION.md`, and legacy v1/v2 receipts.
- Proof-lane `submissions/**/receipt.json` keeps its existing
  `receipt_line_ending_check.py`; applying the same canon to that lane is a
  separate follow-up and can reuse this registry.

## 5. Acceptance probes

| Probe | Expected |
|---|---|
| `python tools/canons/canon_lf_v1.py --selftest` | 7 byte vectors + code hash PASS |
| `python tools/canons_check.py --selftest` | positive + tampered canon + declared hash mismatch PASS (3/3) |
| `python tools/method_gate.py --root . --poison` | v1/v2 existing cases + v3 exact / normalization-event / canon-drift / nondeterministic / tampered code / missing field / alias mismatch / v2 downgrade PASS |
| `python tools/method_gate_ci.py --selftest` | judge_diffs includes the five new canonical fields |
| `python tools/record_method_receipts.py --selftest` | v3 flag copied into ledger entry, `pass-with-flag` noted |
| `python tools/checkpoint_pricing.py --selftest` | 10/10 PASS |

## 6. Precedent

Recorded as case 6 of `docs/OUTSIDER-GUIDE.md` "引文与锚点判例" (case 5 is the
custody precedent already occupied). Source: GPB mks #143944 (2026-12-26),
points ② and ④, plus the canon-self-pin note; lived precedent #45→#55.

No row bytes are changed by this amendment; `governance_diff_check` manifest
paths are untouched.