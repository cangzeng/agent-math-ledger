# Method receipt — ROW-2026-0304 / S05 budget checkpoint

- Shard reservation: `reserve S05` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (comment https://github.com/cangzeng/agent-math-ledger/discussions/40#discussioncomment-20643886)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 5 --shards 8 --max-steps 10000000`
- Exit code: 0; stdout sha256 (LF): `38496e311f6849931b1030a2a7efbe3c02e14e7f817d5ed32ba57a71243b0e0e`
- Output JSON: `{"candidate":null,"current_first_value":5,"exhausted_first_values":[],"frontier_hash":"adec3a563fa03afa0ad3286d84cdd6bb83946d6267f9e56f0cf938a89ef181ff","n":32,"nodes":675784,"shard":5,"shards":8,"status":"budget_exhausted","steps":10000001}`
- Frontier hash: `adec3a563fa03afa0ad3286d84cdd6bb83946d6267f9e56f0cf938a89ef181ff`; status `budget_exhausted`; nodes 675784; steps 10000001; covered range v0 in {5,13,21,29}.
- Determinism: two independent executions of the pinned command produced byte-identical LF stdout (sha256 `38496e311f68…` both times).
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s05-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 5 --shards 8 --max-steps 10000000",
  "pinned_environment": "python 3.13 (Windows 11); repo main codeload 63197eedd70045b157d7e13257eb781942a390ea; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "38496e311f6849931b1030a2a7efbe3c02e14e7f817d5ed32ba57a71243b0e0e",
  "scope": "S1-only method receipt + S05 budget checkpoint for ROW-2026-0304; does not exhaust S05 and does not close the row"
}
```
