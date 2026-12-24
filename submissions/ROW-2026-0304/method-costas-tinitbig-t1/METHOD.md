# Method receipt — ROW-2026-0304 / T1 starter checkpoint (tinitbig first submission)

- First submission of a new external account (keys-registry key `tinitbig-2026-12-24` registered in the accompanying PR; control proof attached).
- Starter task per discussion #42 (起步页): T1 复算 S00 干跑检查点 — deterministic, occupies no shard reservation.
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000`
- Exit code: 0; stdout sha256 (235 B, single-line JSON, LF; raw == LF): `492d7c34288f17121b7a32468f189e53eac6724f4b64d7a606eee693d9db7383` — **matches the frozen starter-page value `492d7c34…7383` byte-for-byte**.
- Output JSON: `{"candidate":null,"current_first_value":0,"exhausted_first_values":[],"frontier_hash":"25e64c3bc33edaceefb421a3c2da8ddfb57ba176f6d839648a97150dbd0a0f68","n":32,"nodes":323,"shard":0,"shards":8,"status":"budget_exhausted","steps":5001}`
- Environment selftest: `python tools/costas_search.py --selftest` -> `SELFTEST OK` (n=2..5 hits, duplicate-permutation refusal, deterministic checkpoint all PASS).
- This is a deterministic dry-run checkpoint; it does not exhaust S00, occupies no reservation, and never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-tinitbig-t1-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "492d7c34288f17121b7a32468f189e53eac6724f4b64d7a606eee693d9db7383",
  "scope": "S1-only starter method receipt (T1 dry-run checkpoint) for ROW-2026-0304; no reservation occupied, does not close the row"
}
```
