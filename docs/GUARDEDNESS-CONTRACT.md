# 判据契约 v2（Guardedness Contract）

> 2026-12-17，机读真源：`data/machine-guardedness.json`（schema `machine-guardedness/v2`），审计器：`tools/guardedness_audit.py`。
> 来源锚点：A_08 定义 3.1 / 定理 A / 定义 4.1；A_12 五道边界、三型判据与降级规则。

## 1. 五分量契约

每条守卫/边界按 A_08 定义 4.1 写成五分量：

1. **输入（input）**：被检查的对象（文件、收据、行、提交目录）。
2. **过程（process）**：可跑步骤或评审步骤（`guard` / `file` / `test` / `rule`）。
3. **输出（output）**：账本中的记录（`last_run` / `last_computed` / 审计行）。
4. **决策值（decision values）**：固定为 `pass` / `fail` / `undetermined`。
5. **停机规则（stop rule）**：超时、不可辨诊断或证据不足时必须报 `undetermined`，不得报绿。

## 2. 判据三型（A_12）

- **A 型**：有限对象 + 复算规则（必须有守卫文件与 `last_run` 复算记录）。
- **B 型**：归约到已知硬核/不可判定结果（必须写明定理级引用或归约对象）。
- **C 型**：代理量 + 偏差披露（必须披露代理偏差）。
- **policy**：设计禁令/触发规则，不进机器守卫分母；必须带 `rule` 与 `enforcement`。

`criterion_type` **由登记处人工指派**；A_12 定理 A(iv)（Rice）说明归类不能完全机械化。审计器不自动猜类型。

## 3. 审计三问与计算期

`tools/guardedness_audit.py` 在原有 S0–S4 上增加：

- **Q1 类型**：每条都有合法的 `criterion_type`、`decision_values`、`stop_rule`、`human_entry_point`。
- **Q2 最低要求**：A 型有文件 + 复算记录；B 型有定理级/归约引用；C 型有偏差披露；policy 有 rule + enforcement。
- **Q3 降级**：每条 `downgrade` 必须同时写明 **失效层 / 失效程度 / 剩余可用**。
- **Q4 计算期**：每条有 `computation_due`（本次统一为 `2026-Q4`）；缺 `last_computed` 记 `UNCOMPUTED` 债务并列出，不算通过，也不隐藏。

## 4. 仪器的保真边界

- 一条 `guard` 的输出必须自报仪器（机器检查/人工评审/触发审计），不得把人工句子伪装成机器运行结果（A_08 定理 A 的失效正交性）。
- `machine` 只表示有机器守卫文件；是否最近复跑看 `last_run` 与 Q4 债务。
- 降级陈述不是备注，而是边界失效时的剩余可用性承诺；写不出来就说明边界尚未入账。

## 5. 当前读数（2026-12-17）

- 21 行：18 `machine` + 1 `human` + 2 `policy`；机器守卫 18/19（94.7%），残余 1/19。
- Q1 21/21、Q2 21/21、Q3 21/21 通过；Q4 债务 0 条：`TS-enc-04` 于 2026-12-17 复跑 `build_external_pages.py`（51 卡/51 页/1 索引，`external/` 零漂移）后清零；`TS-enc-05` 同日完成人工层复核记录后清零。