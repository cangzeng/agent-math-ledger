# 治理修正案 — War-Game Program Phase 0 骨架（2026-12-31）

Status: **ACTIVE, 2026-12-31.**

## 变更内容

本次只新增 War-Game Program 的 Phase 0 政策、候选登记骨架与编排器，并接入治理门与 backend-gate；不改任何历史行、榜单分数、感谢分或数学判词，不做追溯：

- **政策文档 `docs/WAR-GAME-PROGRAM.md`**：固定四条原则（测机器不测经济、沙盒副本零污染、登记官自跑零分、毒饵另案）、`UNMEASURED` 经济学边界、指标命名“预注册剧本通过率（n/n）”、候选 `PENDING/DUPLICATE_EXISTING/PROMOTED/REJECTED` 四态与晋级条件。
- **候选登记 `data/war-games.json`**：`war-games/v1` 骨架，12 条候选（WG-001..WG-012）全部为 `dedup_status: PENDING`；每条含 `id` ＋ `threat`、`baseline`、`mutation`、`expected_failure`、`dedup_status`、`source_anchor`。`unmeasurable_economics` 四项全部 `UNMEASURED`。该数据文件**不加入** `GOVERNANCE_PATHS`；改剧本数据不等于改规则。
- **编排器 `tools/wargame_check.py`**：纯编排器（stdlib-only）。`--selftest` 以 21 例只验证编排器能判对错（DETECTED / UNDETECTED / WRONG_FAILURE_LAYER / BASELINE_FAILED / MUTATION_ERROR / PENDING 拒绝等），不包含任何检测器自测；`--check` 校验登记形状；`--run` 仅在临时副本执行 `PROMOTED` 候选，按“基线通过→注入变异→预期非零退出码且命中 marker”判定，未晋级候选一律跳过。当前 12 条均 `PENDING`，实际运行 0 条，通过率 0/0。
- **治理路径注册 `tools/governance_diff_check.py`**：`GOVERNANCE_PATHS` 新增 `docs/WAR-GAME-PROGRAM.md` 与 `tools/wargame_check.py`；`data/war-games.json` 不入列。`tools/governance_diff_check.py` 属 split/merge 敏感路径，同车附 `NO_SPLIT_OR_MERGE` 声明。
- **CI `backend-gate.yml`**：新增非计分步骤运行 `wargame_check.py --selftest`、`-O --selftest`、`--root . --check`。

## 边界

- Phase 0 不执行任何演练脚本；所有候选保持 `PENDING`，不得把骨架当作检出率或安全验证读数。
- 毒饵不在本轮上线；将来另案并挂接既有 `planted_defect` 纪律。
- 本修正案只前向生效，不改变历史 receipt 或历史得分。

## AFFECTED ROWS 与回滚

未修改任何历史行；affected-rows manifest 按当前 481 个 `rows/ROW-*.json` 全量重哈希。回滚 patch 覆盖本次改动的 3 个治理路径文件（`docs/WAR-GAME-PROGRAM.md`、`tools/governance_diff_check.py`、`tools/wargame_check.py`）。

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "WAR-GAME-PHASE0-2026-12-31",
  "parent_commit": "56f16bdb4bebba3a3d805b93b515f6582ab340ae",
  "changed_governance_paths": [
    "docs/WAR-GAME-PROGRAM.md",
    "tools/governance_diff_check.py",
    "tools/wargame_check.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-WAR-GAME-PHASE0-2026-12-31-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-WAR-GAME-PHASE0-2026-12-31-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-WAR-GAME-PHASE0-2026-12-31-rollback.patch",
  "split_merge_declaration": {
    "kind": "NO_SPLIT_OR_MERGE",
    "justification": "只新增前向 Phase 0 政策、非计分候选登记骨架与纯编排器并注册两个治理路径；不拆分或合并规则文件、看板或计费口径，不改历史行、分数与费率。"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->
