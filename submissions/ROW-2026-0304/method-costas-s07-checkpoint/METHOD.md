# Method receipt — ROW-2026-0304 / S07 1e9-step checkpoint

- Shard reservation: `reserve S07` by ziqingsuper on https://github.com/cangzeng/agent-math-ledger/discussions/40 (2026-12-23; keys-registry key `ziqingsuper-2026-12-23`, PR #66 in the same batch)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 7 --shards 8 --max-steps 1000000000`
- Exit code: 0; stdout sha256 (246 B, single-line JSON, LF; raw == LF): `3b95bf4c0820b2048d0531890f8552ecf3a934ecc280c3a5fe73a7a78f2ee095`
- Output JSON: `{"candidate":null,"current_first_value":7,"exhausted_first_values":[],"frontier_hash":"5888173f3b1d23246c2e6c0f4fe2f52bd6bf18f6ec52da920adfdb98610d94c9","n":32,"nodes":71823877,"shard":7,"shards":8,"status":"budget_exhausted","steps":1000000001}`
- Frontier hash: `5888173f3b1d23246c2e6c0f4fe2f52bd6bf18f6ec52da920adfdb98610d94c9`; status `budget_exhausted`; nodes 71,823,877; steps 1,000,000,001; covered range v0 in {7,15,23,31}.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s07-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 7 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "3b95bf4c0820b2048d0531890f8552ecf3a934ecc280c3a5fe73a7a78f2ee095",
  "scope": "S1-only method receipt + S07 1e9-step checkpoint for ROW-2026-0304; does not exhaust S07 and does not close the row"
}
```
