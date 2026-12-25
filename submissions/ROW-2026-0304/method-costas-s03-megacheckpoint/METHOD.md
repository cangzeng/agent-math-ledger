# Method receipt — ROW-2026-0304 / S03 1e9-step megacheckpoint

- Shard reservation: S03 held by hong9great (reservation in https://github.com/cangzeng/agent-math-ledger/discussions/40; the 1e8 checkpoint for S03 was merged as PR #52)
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- Command: `python tools/costas_search.py --n 32 --shard 3 --shards 8 --max-steps 1000000000`
- v2 rewrite (2026-12-25): schema `aml-method-receipt/v2`, receipt_class `checkpoint`, embedded checkpoint + coverage_estimate, after the method-gate CI refused v1 for new submissions (PR #75 REFUSED on 2026-12-24; all measured facts unchanged — same run, same stdout hash, same frontier).
- Exit code: 0; stdout sha256 (246 B, single-line JSON, LF; raw == LF): `b5e16b50754fe9a9c8243fd34d9b0be61e1459ec627ca99ec51de9ae05c13363`
- Brings the recorded S03 frontier from 6,992,421 nodes (1e8, PR #52) to 70,419,459 nodes — parity with the other 1e9 shards.
- This is a deterministic budget checkpoint, not an exhausted negative result and not a hit; ROW-2026-0304 remains open/SUSPENDED and this method receipt never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "method_id": "costas-s03-megacheckpoint",
  "receipt_class": "checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 3 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "b5e16b50754fe9a9c8243fd34d9b0be61e1459ec627ca99ec51de9ae05c13363",
  "scope": "S1-only method receipt + S03 1e9-step megacheckpoint for ROW-2026-0304; does not exhaust S03 and does not close the row",
  "checkpoint": {
    "command": "python tools/costas_search.py --n 32 --shard 3 --shards 8 --max-steps 1000000000",
    "n": 32,
    "shard": 3,
    "shards": 8,
    "status": "budget_exhausted",
    "nodes": 70419459,
    "steps": 1000000001,
    "frontier_hash": "b154be4f2c52e9df890baed18050ca988b376c01d9eae6e586cfc621adf290ab"
  },
  "coverage_estimate": {
    "schema": "aml-coverage-estimate/v1",
    "estimator": "unpruned-permutation-tree-nodes-v1",
    "estimator_sha256": "1db49c010058051209264ac258e3358b594bea75b8cfd163badccd103a6ed3de",
    "n": 32,
    "shard": 3,
    "shards": 8,
    "official_shard": "S03",
    "official_shards": 8,
    "numerator_nodes": 70419459,
    "denominator_nodes": "56516616951298223847284660182018924",
    "coverage_ratio_sci": "1.25e-27",
    "coverage_log10": -26.904,
    "basis": "nodes / (|V0_official| * sum_{k=1}^{n-2} P(n-1,k)); cumulative from start; unpruned permutation-tree upper bound",
    "terminal": false
  }
}
```
