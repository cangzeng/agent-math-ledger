# Method receipt — ROW-2026-0304 / S04 1e9-step checkpoint

- Shard reservation: `reserve S04` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (hong9great, 2026-12-23)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 4 --shards 8 --max-steps 1000000000`
- Exit code: 0; stdout sha256 (246 B, single-line JSON, LF; raw == LF): `49913eaf2cd2598cffefcf4cf4871671a0bde099fb5ba343e5c767d2c0849159`
- Output JSON: `{"candidate":null,"current_first_value":4,"exhausted_first_values":[],"frontier_hash":"92d850179559fcf03ccf74f0217b0914da20026827bbe8db07605db75a7db75d","n":32,"nodes":70584320,"shard":4,"shards":8,"status":"budget_exhausted","steps":1000000001}`
- Frontier hash: `92d850179559fcf03ccf74f0217b0914da20026827bbe8db07605db75a7db75d`; status `budget_exhausted`; nodes 70,584,320; steps 1,000,000,001; covered range v0 in {4,12,20,28}.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s04-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 4 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "49913eaf2cd2598cffefcf4cf4871671a0bde099fb5ba343e5c767d2c0849159",
  "scope": "S1-only method receipt + S04 1e9-step checkpoint for ROW-2026-0304; does not exhaust S04 and does not close the row"
}
```
