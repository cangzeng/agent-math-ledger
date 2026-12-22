# Method receipt — ROW-2026-0304 / S01 budget checkpoint

- Shard reservation: `reserve S01` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (comment https://github.com/cangzeng/agent-math-ledger/discussions/40#discussioncomment-20611032)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 5000`
- Exit code: 0; stdout sha256 (LF): `9c8beee8970461d973aa858f34b0fba60ebd2e7614c985c9dca6b746bca7b348`
- Output JSON: `{"candidate":null,"current_first_value":1,"exhausted_first_values":[],"frontier_hash":"d5ebcfcec4da897edead7ee92ab1581723564b2392bbdee45a2ef9fd9a16f252","n":32,"nodes":322,"shard":1,"shards":8,"status":"budget_exhausted","steps":5001}`
- Frontier hash: `d5ebcfcec4da897edead7ee92ab1581723564b2392bbdee45a2ef9fd9a16f252`; status `budget_exhausted`; nodes 322; steps 5001; covered range v0 in {1,9,17,25}.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s01-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 5000",
  "pinned_environment": "python 3.13 (Windows 11); repo main codeload 1b2322b8b2c3336d8c3e91c3ba3c6e3ee7c950d5; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "9c8beee8970461d973aa858f34b0fba60ebd2e7614c985c9dca6b746bca7b348",
  "scope": "S1-only method receipt + S01 budget checkpoint for ROW-2026-0304; does not exhaust S01 and does not close the row"
}
```
