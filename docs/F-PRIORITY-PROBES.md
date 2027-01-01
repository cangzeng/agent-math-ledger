# F1 / F2 / F3 / F6 可复跑实测件

本文件只记录四个可被外部复跑、可被反例击穿的只读/前向校验件；它们不替代数学证明，不改变历史行与费率。

## F1 — 衰减窗口抽取

- 文件：`tools/decay_scan.py`，基线 `data/decay-window-report.json`
- 复跑：
  `python tools/decay_scan.py --selftest`
  `python tools/decay_scan.py --root . --check`
- 固定基线：probe 类 `proof.lean_s2@1` 开放 147 卡、147 个不同 task id、147 个不同 row，W=5，选中 `EXT-FC-0077, EXT-OEIS-0006, EXT-FC-0048, EXT-FC-0018, EXT-FC-0098`。
- 可被击穿点：同一 row 多卡、task id 重复、不同 task 数不足 W、星空仓未报告——均必须显式失败，不得静默跳过。

## F2 — 感谢榜多解释与规范声明

- 文件：`tools/thanks_board.py`，基线 `data/thanks-confluence-report.json`
- 复跑：
  `python tools/thanks_board.py --selftest`
  `python tools/thanks_board.py --root . --check`
- 当前基线：`fiber_count=0, independent_samples=0, state=EMPTY`；多解释阈值 `2s-1` 与唯一候选阈值 `2s` 已由 selftest 覆盖。
- 可被击穿点：同 actor+target 多版本未折叠、格式差异重复计 fiber、`2s-1` 声称唯一识别、非法可选字段。
- 注：本轮未改感谢榜费率，也未新增感谢榜 suggestion 行。

## F3 — 四顶点拆分/合并无损性

- 文件：`tools/split_merge_audit.py`，基线 `data/split-merge-audit.json`
- 复跑：
  `python tools/split_merge_audit.py --selftest`
  `python tools/split_merge_audit.py --root . --check`
- 定义与正确 witness（clarification，不改工具/基线）：`docs/F3-SPLIT-MERGE-DEFINITION.md`。lossless = min(mu, b) <= lambda2 + 1e-9；mu 为块常数通道，b 为块内零和通道；只算 mu 只有 79 对，完整两通道并集为 170 对。
- 固定基线：38 个连通简单图、每图 13 个非平凡 2/3 块划分、494 对；lossless 170；refinement 252 边 / 72 失败；coarsening 216 边 / 36 失败。
- 最小见证：P4 refinement 泄漏 √2−1（粗划分 `{0,3}|{1,2}` 的 mu=2、b=lambda2；细化 `{0}|{1,2}|{3}` 的 mu=1、b=3）；triangle-tail coarsening 泄漏 1/3（粗化前 mu=1、b=3；粗化后 mu=4/3、b=3）。
- 治理接入：`tools/governance_diff_check.py` 对敏感路径要求 `split_merge_declaration`；把已知有泄漏见证宣称为 lossless 会被 selftest 拒绝。

## F6 — 有限判定表模板

- 文件：`docs/FINITE-DECISION-TABLE.md`、`data/finite-decision-table-example.json`、`tools/finite_decision_table_check.py`
- 复跑：
  `python tools/finite_decision_table_check.py --selftest`
  `python tools/finite_decision_table_check.py --root . --check`
- 固定基线：3 变量、支撑秩 2、支撑规模上限 2，枚举数 `C(3,<=2)=6`；`solution_precision=exact_rational`；三态 `PASS/FAIL/UNDECIDED` 齐全，`coerce_undecided_to_pass=false`。
- 边界：只做信息级形状检查，不证明数学命题，不把 UNDECIDED 压成 PASS。
