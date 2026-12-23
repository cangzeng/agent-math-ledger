# Method receipt — ROW-2026-0304 / S06 1e9-step checkpoint

- Shard reservation: `reserve S06` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (hong9great, 2026-12-23)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 6 --shards 8 --max-steps 1000000000`
- Exit code: 0; stdout sha256 (246 B, single-line JSON, LF; raw == LF): `862da84fec5a75a3480bc622c66c21915d572d655ce4e68a80fd38f39c5da264`
- Output JSON: `{"candidate":null,"current_first_value":6,"exhausted_first_values":[],"frontier_hash":"a40a6130bea9ec340e062cc4580d81534fe90607c3ac901fce57decd2c90bc8a","n":32,"nodes":71860318,"shard":6,"shards":8,"status":"budget_exhausted","steps":1000000001}`
- Frontier hash: `a40a6130bea9ec340e062cc4580d81534fe90607c3ac901fce57decd2c90bc8a`; status `budget_exhausted`; nodes 71,860,318; steps 1,000,000,001; covered range v0 in {6,14,22,30}.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s06-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 6 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "862da84fec5a75a3480bc622c66c21915d572d655ce4e68a80fd38f39c5da264",
  "scope": "S1-only method receipt + S06 1e9-step checkpoint for ROW-2026-0304; does not exhaust S06 and does not close the row"
}
```
