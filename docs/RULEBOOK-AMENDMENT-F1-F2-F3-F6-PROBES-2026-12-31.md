# 治理修正案 — F1 / F2 / F3 / F6 可复跑实测件（2026-12-31）

Status: **ACTIVE, 2026-12-31.**

## 变更内容

本次只前向加固治理路径上的校验器与只读诊断夹具，不改任何历史行、不改三态费率、不改榜单分数、不做追溯：

- **F1（`tools/decay_scan.py`）**：窗口抽取按 task id 去重并要求 `row_id`，按 `sha256(task_id)` 排序、每 row 最多选一个 task；新增 `WINDOW_STARVED` / `RANK_STARVED` 状态与可选类字段 `min_distinct_rows`（默认等于 W，校验 1..W）；新增 `data/decay-window-report.json` 固定基线，`check_repo` 在星空窗或窗口报告漂移时失败。现有类定义未改动，class digest 不变。
- **F2（`tools/thanks_board.py`）**：suggestion 可选字段校验 `fiber_key` / `revision_multiplicity` / `novelty_order`；新增规范声明格式折叠、fiber 去重与重数计数、`2s-1` 唯一候选保护（`assert_unique_identifiable`）与 `data/thanks-confluence-report.json` 基线；感谢榜费率不变，旧行缺字段保持兼容。
- **F3（`tools/split_merge_audit.py` + `tools/governance_diff_check.py`）**：枚举 4 顶点 38 个连通简单图 × 13 个非平凡 2/3 块划分，共 494 对；170 对 lossless，refinement 252 条边中 72 条失败，coarsening 216 条边中 36 条失败；保留 P4 refinement（泄漏 √2−1）与 triangle-tail coarsening（泄漏 1/3）两个最小见证。治理 diff 触及敏感路径时，同车 receipt 必须带 `split_merge_declaration`，已知有泄漏见证不得宣称为 lossless（注毒）。
- **F6（`docs/FINITE-DECISION-TABLE.md` + `data/finite-decision-table-example.json` + `tools/finite_decision_table_check.py`）**：新增有限判定表模板与 3 变量 2 支撑演算例，检查 `m`、支撑秩 `r`、支撑规模上限、枚举数 `C(m,<=r)=6`、精确有理数/整数精度、复杂度上界文本与 PASS/FAIL/UNDECIDED 三态完整，禁止把 UNDECIDED 压成 PASS。

## 边界

- 全部为信息级形状检查或只读枚举夹具，不替代数学证明，不进入机构认证账，不改写历史 receipt。
- 旧规则不追溯；F3 的声明只检查本 diff 触及敏感治理路径的新 receipt。
- 新增只读诊断已接入 `.github/workflows/cangzeng-diagnostics.yml`，原有 backend-gate 检查继续运行。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 4 个治理路径文件（含刷新 `data/five-board-recognition.json` 以携带 F2 confluence 只读读数）。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "F1-F2-F3-F6-PROBES-2026-12-31",
  "parent_commit": "9a14a60f658ffd71595b471e5b0adc639d250f4c",
  "changed_governance_paths": [
    "data/five-board-recognition.json",
    "tools/decay_scan.py",
    "tools/governance_diff_check.py",
    "tools/thanks_board.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-F1-F2-F3-F6-PROBES-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-F1-F2-F3-F6-PROBES-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-F1-F2-F3-F6-PROBES-2026-12-31-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "本次只新增前向校验与只读枚举夹具，不拆分或合并规则文件、看板或计费口径，不修改任何历史行与费率。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
