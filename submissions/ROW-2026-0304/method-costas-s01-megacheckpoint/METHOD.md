# Method receipt — ROW-2026-0304 / S01 1e8-step megacheckpoint

- Shard reservation: **S01 is retained by `david8881818`** (`retained_shards` in `data/shard-cap-policy.json`,
  `DECISION-2026-12-25-SHARD-CAP`); first reserved on
  https://github.com/cangzeng/agent-math-ledger/discussions/40 and the 5,000-step checkpoint merged as
  `submissions/ROW-2026-0304/method-costas-s01-checkpoint`.
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 100000000`
- Exit code: 0; stdout sha256 (244 B, single-line JSON, LF; raw == LF): `ece32207a9021522ddc6cd3151d98c579196b66ad9d0f3410be1b2026224f125`
- Output JSON: `{"candidate":null,"current_first_value":1,"exhausted_first_values":[],"frontier_hash":"36977d5dc71f3b570b35eabdb6293e40ea2f5342b9c3f47fd4a2ba6b6e61b032","n":32,"nodes":6901858,"shard":1,"shards":8,"status":"budget_exhausted","steps":100000001}`
- Frontier hash: `36977d5dc71f3b570b35eabdb6293e40ea2f5342b9c3f47fd4a2ba6b6e61b032`; status `budget_exhausted`; nodes 6,901,858; steps 100,000,001; covered range v0 in {1,9,17,25}.
- Determinism: two independent executions of the pinned command (one direct, one through
  `tools/method_gate.py --run`) produced byte-identical stdout (`ece32207a9021522ddc6cd3151d98c579196b66ad9d0f3410be1b2026224f125` on both).
- Scale: extends the recorded S01 frontier from 33,482 nodes (500k steps, 2026-12-26) to 6,901,858 nodes —
  206.1x, i.e. +2.314 in `coverage_log10` (prior max -30.227 → -27.913).
- CP-2 pricing (evidence, not a claim): previous max `coverage_log10` for this identity on S01 is -30.227;
  the required floor is -29.227; this checkpoint measures -27.913, so the +1.0 margin is cleared.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304
  remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "method_id": "costas-s01-megacheckpoint",
  "receipt_class": "checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 100000000",
  "pinned_environment": "python 3.13.16 (Windows 11); repo main 9e966d5ac9ee3df9854aa05c7f36969618fde643; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "ece32207a9021522ddc6cd3151d98c579196b66ad9d0f3410be1b2026224f125",
  "scope": "S1-only method receipt + S01 1e8-step megacheckpoint for ROW-2026-0304; does not exhaust S01 and does not close the row",
  "checkpoint": {
    "command": "python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 100000000",
    "n": 32,
    "shard": 1,
    "shards": 8,
    "status": "budget_exhausted",
    "nodes": 6901858,
    "steps": 100000001,
    "frontier_hash": "36977d5dc71f3b570b35eabdb6293e40ea2f5342b9c3f47fd4a2ba6b6e61b032"
  },
  "coverage_estimate": {
    "schema": "aml-coverage-estimate/v1",
    "estimator": "unpruned-permutation-tree-nodes-v1",
    "estimator_sha256": "1db49c010058051209264ac258e3358b594bea75b8cfd163badccd103a6ed3de",
    "n": 32,
    "shard": 1,
    "shards": 8,
    "official_shard": "S01",
    "official_shards": 8,
    "numerator_nodes": 6901858,
    "denominator_nodes": "56516616951298223847284660182018924",
    "coverage_ratio_sci": "1.22e-28",
    "coverage_log10": -27.913,
    "basis": "nodes / (|V0_official| * sum_{k=1}^{n-2} P(n-1,k)); cumulative from start; unpruned permutation-tree upper bound",
    "terminal": false
  }
}
```
