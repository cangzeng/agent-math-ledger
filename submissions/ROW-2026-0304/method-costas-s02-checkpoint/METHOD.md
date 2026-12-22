# Method receipt — ROW-2026-0304 / S02 large-budget checkpoint

- Shard reservation: `reserve S02` on https://github.com/cangzeng/agent-math-ledger/discussions/40 (posted by hong9great immediately before this submission)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 2 --shards 8 --max-steps 100000000`
- Exit code: 0; stdout sha256 (244 B, single-line JSON, LF; raw == LF): `e410b52353005ebed591ce7305cca5f6763e48a86baba351c992c4af6982c847`
- Output JSON: `{"candidate":null,"current_first_value":2,"exhausted_first_values":[],"frontier_hash":"a0d6c0b892512848a370be33f911ac65c99743ec6a8487c642b155690fc21192","n":32,"nodes":6963743,"shard":2,"shards":8,"status":"budget_exhausted","steps":100000001}`
- Frontier hash: `a0d6c0b892512848a370be33f911ac65c99743ec6a8487c642b155690fc21192`; status `budget_exhausted`; nodes 6,963,743; steps 100,000,001; covered range v0 in {2,10,18,26}.
- Determinism: two independent executions of the pinned command produced byte-identical stdout (sha256 `e410b523…` both times).
- Scale context: registrar S00 dry-run and the S01 receipt both used `--max-steps 5000` (322–333 nodes); this checkpoint extends the recorded S02 frontier to 6,963,743 nodes (~21,000x the node budget).
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-s02-budget-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 2 --shards 8 --max-steps 100000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "e410b52353005ebed591ce7305cca5f6763e48a86baba351c992c4af6982c847",
  "scope": "S1-only method receipt + S02 large-budget checkpoint for ROW-2026-0304; does not exhaust S02 and does not close the row"
}
```
