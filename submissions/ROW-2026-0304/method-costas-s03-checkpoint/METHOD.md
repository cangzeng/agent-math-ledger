# Method receipt — ROW-2026-0304 / S03 large-budget checkpoint

- Shard reservation: `reserve S03` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (posted by hong9great, 2026-12-22, immediately before this submission)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 3 --shards 8 --max-steps 100000000`
- Exit code: 0; stdout sha256 (244 B, single-line JSON, LF; raw == LF): `25a67495de29362787221e4edc467cb104c088fe4ee7a60483d5e0c4ce652e10`
- Output JSON: `{"candidate":null,"current_first_value":3,"exhausted_first_values":[],"frontier_hash":"76f114eaf6352ffa4325dec452a55778e38922c74f11c6ceebf1a442921a9edb","n":32,"nodes":6992421,"shard":3,"shards":8,"status":"budget_exhausted","steps":100000001}`
- Frontier hash: `76f114eaf6352ffa4325dec452a55778e38922c74f11c6ceebf1a442921a9edb`; status `budget_exhausted`; nodes 6,992,421; steps 100,000,001; covered range v0 in {3,11,19,27}.
- Determinism: two independent executions of the pinned command (one through a byte-exact capture harness) produced byte-identical stdout (sha256 `25a67495…`, 244 B).
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s03-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 3 --shards 8 --max-steps 100000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "25a67495de29362787221e4edc467cb104c088fe4ee7a60483d5e0c4ce652e10",
  "scope": "S1-only method receipt + S03 large-budget checkpoint for ROW-2026-0304; does not exhaust S03 and does not close the row"
}
```
