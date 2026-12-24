# Method receipt — ROW-2026-0304 / T1 starter checkpoint (tinitbig first submission)

- First submission of a new external account (keys-registry key `tinitbig-2026-12-24`, registration PR #76 merged; control proof on file).
- Starter task per discussion #42 (起步页): T1 复算 S00 干跑检查点 — deterministic, occupies no shard reservation.
- v2 rewrite (2026-12-25): schema `aml-method-receipt/v2`, receipt_class `checkpoint`, embedded checkpoint + coverage_estimate, after the method-gate CI refused v1 for new submissions (PR #77 day-1 REFUSED; see thread).
- Harness: `tools/costas_search.py` sha256 `0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00` (harness pin unchanged; v2 is a receipt-format change only, no recompute semantics altered)
- Environment selftest: `python tools/costas_search.py --selftest` -> `SELFTEST OK` (n=2..5 hits, duplicate-permutation refusal, deterministic checkpoint all PASS).
- This is a deterministic dry-run checkpoint; it does not exhaust S00, occupies no reservation, and never closes a row.

```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "method_id": "costas-tinitbig-t1-checkpoint",
  "receipt_class": "checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000",
  "pinned_environment": "python 3.12.7 (Windows 11); repo main codeload ef18da8f3c5c2e1bc4c11ddd5c9c67ff1b38a068; LF stdout; no network",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "492d7c34288f17121b7a32468f189e53eac6724f4b64d7a606eee693d9db7383",
  "scope": "S1-only starter method receipt (T1 dry-run checkpoint) for ROW-2026-0304; no reservation occupied, does not close the row",
  "checkpoint": {
    "command": "python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000",
    "n": 32,
    "shard": 0,
    "shards": 8,
    "status": "budget_exhausted",
    "nodes": 323,
    "steps": 5001,
    "frontier_hash": "25e64c3bc33edaceefb421a3c2da8ddfb57ba176f6d839648a97150dbd0a0f68"
  },
  "coverage_estimate": {
    "schema": "aml-coverage-estimate/v1",
    "estimator": "unpruned-permutation-tree-nodes-v1",
    "estimator_sha256": "1db49c010058051209264ac258e3358b594bea75b8cfd163badccd103a6ed3de",
    "n": 32,
    "shard": 0,
    "shards": 8,
    "official_shard": "S00",
    "official_shards": 8,
    "numerator_nodes": 323,
    "denominator_nodes": "56516616951298223847284660182018924",
    "coverage_ratio_sci": "5.72e-33",
    "coverage_log10": -32.243,
    "basis": "nodes / (|V0_official| * sum_{k=1}^{n-2} P(n-1,k)); cumulative from start; unpruned permutation-tree upper bound",
    "terminal": false
  }
}
```
