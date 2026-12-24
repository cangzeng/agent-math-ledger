# Method receipt — ROW-2026-0304 / S02 1e9-step extension checkpoint

- Shard reservation: `reserve S02` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (hong9great; S02 reservation still active, micro-shards M02/M10/M18/M26 remain offered to others)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 2 --shards 8 --max-steps 1000000000`
- Exit code: 0; stdout sha256 (246 B, single-line JSON, LF; raw == LF): `6533b4ac9d31ca8bd111e67859aeca6fe49ba95772acf6ee1410e3654df58cd5`
- Output JSON: `{"candidate":null,"current_first_value":2,"exhausted_first_values":[],"frontier_hash":"85dc06f5113c2e2d25166c60b093237f0d700f0e64536182ba85548e54c4e930","n":32,"nodes":70792756,"shard":2,"shards":8,"status":"budget_exhausted","steps":1000000001}`
- Frontier hash: `85dc06f5113c2e2d25166c60b093237f0d700f0e64536182ba85548e54c4e930`; status `budget_exhausted`; nodes 70,792,756; steps 1,000,000,001; covered range v0 in {2,10,18,26}.
- Determinism: two independent executions of the pinned command produced byte-identical stdout (sha256 `6533b4ac…`).
- Scale: extends the S02 recorded frontier from 6,963,743 nodes (1e8 receipt, merged PR #50) to 70,792,756 nodes — a further ~10x.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s02-megacheckpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 2 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "6533b4ac9d31ca8bd111e67859aeca6fe49ba95772acf6ee1410e3654df58cd5",
  "scope": "S1-only method receipt + S02 1e9-step extension checkpoint for ROW-2026-0304; does not exhaust S02 and does not close the row"
}
```
