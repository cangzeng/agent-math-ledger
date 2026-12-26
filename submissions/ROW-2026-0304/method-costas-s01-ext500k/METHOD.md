# Method receipt — ROW-2026-0304 / S01 500k-step extension checkpoint

- Shard reservation: **S01 is held by `david8881818`** — `retained_shards` in `data/shard-cap-policy.json` (`DECISION-2026-12-25-SHARD-CAP`), reservation first recorded in https://github.com/cangzeng/agent-math-ledger/discussions/40 and the 5,000-step checkpoint merged as `submissions/ROW-2026-0304/method-costas-s01-checkpoint`.
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 500000`
- Exit code: 0; stdout sha256 (239 B, single-line JSON, LF; raw == LF): `cf8ec05d56f83e6c461fde864887a133954cf545b31c6218ae6b56720d069146`
- Output JSON: `{"candidate":null,"current_first_value":1,"exhausted_first_values":[],"frontier_hash":"94f787a885d8fb14d50508aad0bd4a56744ad7d3a4b3e8e830498dafc57090a8","n":32,"nodes":33482,"shard":1,"shards":8,"status":"budget_exhausted","steps":500001}`
- Frontier hash: `94f787a885d8fb14d50508aad0bd4a56744ad7d3a4b3e8e830498dafc57090a8`; status `budget_exhausted`; nodes 33,482; steps 500,001; covered range v0 in {1,9,17,25}.
- Determinism: two independent executions of the pinned command produced byte-identical stdout (sha256 `cf8ec05d…` on both).
- Scale: extends the recorded S01 frontier from 323 nodes (5,000-step checkpoint, 2026-12-22) to 33,482 nodes — 103.7x, i.e. +2.017 in `coverage_log10`.
- CP-2 pricing (evidence, not a claim): previous max `coverage_log10` for this identity on S01 is -32.244; the required floor is -31.244; this checkpoint measures -30.227, so the +1.0 margin is cleared.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "method_id": "costas-s01-ext500k",
  "receipt_class": "checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 500000",
  "pinned_environment": "python 3.13.16 (Windows 11); repo main 78133822d961d49527c31d5dc5e516938c02e9f6; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "cf8ec05d56f83e6c461fde864887a133954cf545b31c6218ae6b56720d069146",
  "scope": "S1-only method receipt + S01 500k-step extension checkpoint for ROW-2026-0304; does not exhaust S01 and does not close the row",
  "checkpoint": {
    "command": "python tools/costas_search.py --n 32 --shard 1 --shards 8 --max-steps 500000",
    "n": 32,
    "shard": 1,
    "shards": 8,
    "status": "budget_exhausted",
    "nodes": 33482,
    "steps": 500001,
    "frontier_hash": "94f787a885d8fb14d50508aad0bd4a56744ad7d3a4b3e8e830498dafc57090a8"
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
    "numerator_nodes": 33482,
    "denominator_nodes": "56516616951298223847284660182018924",
    "coverage_ratio_sci": "5.92e-31",
    "coverage_log10": -30.227,
    "basis": "nodes / (|V0_official| * sum_{k=1}^{n-2} P(n-1,k)); cumulative from start; unpruned permutation-tree upper bound",
    "terminal": false
  }
}
```
