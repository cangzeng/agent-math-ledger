# REPAIR-CONSTITUTION.md — 大错误修复宪章（2026-12-10）

> 依据：附件一③（修复三句）+ 附件二 P6（L 篇依赖闭包五条）。修复登记在 `data/repair-log.json`。
> 总纪律：**修复只追加不改写；历史失败永久保留；修复成本默认登记处承担，例外须记名。**

## 1. 三条总账原则

1. **只追加**：`history` / `run-proof.json` / `repair-log.json` 只追加新条目，不得覆盖或删除历史失败记录。
2. **失败留痕**：被拒尝试产生收据行（负结果），不消耗预算；历史绿运行不被本次修复擦掉。
3. **成本归属**：修复成本默认由登记处承担；转嫁给 executor 或外部 claimant 的例外必须记名。

## 2. 依赖闭包五条（L 篇）

1. **指针独立成字段**：`instrument_version` / `library_version` / `clause_version` / `consumes` 独立登记，运行时禁止回填。
2. **伤口按依赖边前驱闭包计算**：源集按发现时刻冻结，伤口 `W(x) = cl({v : inst(v)=x})` 沿依赖边前驱闭包求得；**禁止用时间切片代替依赖闭包**。
3. **处置单六字段缺一不算处置**：`book_value`、`recoverable_value`、`difference`、`pledge_allocation`、`residual`、`disposal_class ∈ {reversible, compensable, residual}`。
4. **修复序必须是依赖偏序的线性扩展**：若 `u` 消费 `v` 且 `v ∈ W`，则 `v` 必须先于 `u` 修复；遇序错误即停并重排，禁止打补丁硬跑。
5. **重启三比率同时刻快照**：`capital_ratio`、`instrument_replacement_ratio`、`public_reverification_ratio` 三者在同一时刻快照均 ≥ τ；**残差不可擦除**（`residual > 0` 不得标记为 `disposed`）。

## 3. 处置分类（穷尽且互斥）

| disposal_class | 含义 | 残差 |
|---|---|---|
| `reversible` | 可完全回滚，伤口闭合 | residual = 0 |
| `compensable` | 可补偿，差额登记 pledge 分配 | residual ≥ 0 记名 |
| `residual` | 不可消除的残差，永久留痕 | residual > 0，禁止擦除 |

## 4. 机器闸（附件二 P6）

- `tools/wound_closure.py`：读 `rows/*.json` 的 `instrument` 与 `consumes` 边，BFS/DFS 线性时间输出受污染行集合 `W`。
- `checker/repair_order_gate.py`：给定修复序列 π，检查是否违反偏序；注毒反测三例必须 `CAUGHT` exit 1：
  - `--poison-time-slice`：用事故时间戳切片代替依赖闭包；
  - `--poison-illegal-order`：先修下游消费行、后修上游污染源；
  - `--poison-erase-residual`：把 `residual > 0` 标记为 `disposed`。
