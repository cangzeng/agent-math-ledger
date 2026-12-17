# 证明次序两账分类施工记录（v0.4 增量）

来源文件：`data/proof-order-accounts.json`（schema `proof-order-accounts/v1`）。
生成器 `tools/make_tasks.py` 与 `tools/make_feed.py` 读取该文件的 `accounts`，按 `task_id` / `card_id` 覆盖 `strength_account` 与 `width_class`；没有收录的卡继续保留 `UNMEASURED`，不猜填。

## 已做批次

### Batch 1（2026-12-17）：16 张 `ADMISSIBLE` 卡的 `strength_account`

- 范围：当前 `tasks.json` 中状态为 `ADMISSIBLE` 的全部 16 张卡。
- 赋值：`strength_class = "computable"`。
- 依据：每张卡都有 `closure_admissible=true`、`pinned_command` 与有限复算/枚举/文本核对命令（见 `data/proof-order-accounts.json` 的逐卡 `basis`）。
- 结果：`tasks.json` 250 卡中 `computable` 16、`UNMEASURED` 234；feed math 223 卡中 `computable` 16、`UNMEASURED` 207；physics 47 与 falsification 13 不受影响，仍为 `UNMEASURED`。
- 门禁：`audit_feed` 0 违规、`feed_check` 0 问题、`guardedness_audit` PASS、`rules_lint` 0 错误；`ADMISSIBLE=16` 未变。

### Batch 2（2026-12-17）：51 张 external OEIS 卡的 `width_class`

- 范围：`external/cards.json` 中全部 51 张 `EXT-OEIS-*` 卡。
- 赋值：`width_class = "finite"`（同胚型为单点 1̅）。
- 依据：51 张卡的陈述均为按序列指标 `n` 的逐点等式恒等式；每个坐标的值见证唯一，见证类 `W(A)` 为单点集。`width_basis` 已逐卡写入账户源。
- 结果：`tasks.json` 250 卡中 `width_class=finite` 51、`null` 199；`null` 按 v0.4 草案表示其余卡不适用，不是欠账。

### Batch 3（2026-12-17）：9 张“Currently decidable”有限判定卡的 `strength_account`

- 范围：`MATERIAL_DEBT` 3 张（`0197/T1-table`、`0198/T1-search`、`0202/T1-recompute`）与 `ARTIFACT_OPEN` 6 张（`0217/A1-artifact`、`0219/A1-artifact`、`0220/A1-artifact`、`0221/A1-artifact`、`0222/A1-artifact`、`0223/A1-artifact`）。
- 赋值：`strength_class = "computable"`。
- 依据：这 9 张卡面均明确写有 “Currently decidable”，且决定方式是有限对象/有限重放（群特征标表、有限有界搜索、整数复算、逐行表回放、有限窗口静态检查、固定普查窗口）；逐卡 `basis` 已写入账户源。
- 结果：`accounts` 总数 76；`tasks.json` 中 `strength_class=computable` 总数 25（原 16 + 本批 9），`UNMEASURED` 225。

### Batch 4（2026-12-17）：6 张显式算术层级卡的 `strength_account`

- 范围：`MATERIAL_DEBT` 2 张（`0005/Pi1`、`0005/U1`）与 `ARTIFACT_OPEN` 4 张（`0238/A1-artifact`、`0239/A1-artifact`、`0241/A1-artifact`、`0242/A1-artifact`）。
- 赋值：`0005/Pi1`、`0005/U1` 为 `Π⁰₂-hard`（卡面明写 TOT 为 Π₂ 完全且不可判定）；`0238`、`0239`、`0241`、`0242` 为 `pi`（卡面证书类明确为 Pi，或明写消失判据是 Π₂ 条件）。
- 结果：`accounts` 总数 82；`tasks.json` 中 `strength_class` 分布为 `computable` 25、`pi` 4、`Π⁰₂-hard` 2、`UNMEASURED` 219。

### Batch 5（2026-12-17）：4 张有限重算/有限状态判定卡的 `strength_account`

- 范围：`0009/T2-dual`、`0196/T1-recompute`、`0248/A1-artifact`、`0254/A1-artifact`。
- 赋值：`strength_class = "computable"`。
- 依据：卡面给出有限重放/有限判定程序：双 lane 计分板按 pinned tags 重跑；`0196` 的通过判据为有限秩扫描（连续三步秩不变）且给出 `O(Nd^3)` 成本界；`0248` 在有限格上判定异步终点关系；`0254` 从有限 modular S-matrix 数据计算 κ。`0196` 的 Table 4.1 常数缺失属于数据债，不改变其判定程序的可计算性分类。
- 结果：`accounts` 总数 86；`tasks.json` 中 `strength_class` 分布为 `computable` 29、`pi` 4、`Π⁰₂-hard` 2、`UNMEASURED` 215。

### Batch 6（2026-12-17）：external OEIS 卡 `strength_account` 第 1 组（11 张）

- 范围：按 `task_id` 排序的 external 卡前 11 张（`EXT-OEIS-0001` 起）。
- 赋值：`strength_class = "pi"`。
- 依据：这些卡均为按序列指标 `n` 的逐点等式恒等式，陈述是普遍全称恒等式（Pi 类）；宽度分类仍保留 Batch 2 的 `width_class = "finite"` 与 `width_basis`。

### Batch 7（2026-12-17）：external OEIS 卡 `strength_account` 第 2 组（10 张）

- 范围：按 `task_id` 排序的 external 卡第 12–21 张。
- 赋值：`strength_class = "pi"`。
- 依据：同 Batch 6，逐点等式恒等式为普遍全称陈述（Pi 类）；保留既有 `width_class = "finite"` 读数。

### Batch 8（2026-12-17）：external OEIS 卡 `strength_account` 第 3 组（10 张）

- 范围：按 `task_id` 排序的 external 卡第 22–31 张。
- 赋值：`strength_class = "pi"`。
- 依据：同 Batch 6–7，逐点等式恒等式为普遍全称陈述（Pi 类）；保留既有 `width_class = "finite"` 读数。

### Batch 9（2026-12-17）：external OEIS 卡 `strength_account` 第 4 组（10 张）

- 范围：按 `task_id` 排序的 external 卡第 32–41 张。
- 赋值：`strength_class = "pi"`。
- 依据：同 Batch 6–8，逐点等式恒等式为普遍全称陈述（Pi 类）；保留既有 `width_class = "finite"` 读数。

### Batch 10（2026-12-17）：external OEIS 卡 `strength_account` 第 5 组（10 张）

- 范围：按 `task_id` 排序的 external 卡第 42–51 张（余下全部 external 卡）。
- 赋值：`strength_class = "pi"`。
- 依据：同 Batch 6–9，逐点等式恒等式为普遍全称陈述（Pi 类）；保留既有 `width_class = "finite"` 读数。

### Batch 11（2026-12-17）：4 张有界/有限证书卡的 `strength_account`

- 范围：`0225/A1-artifact`、`0226/A1-artifact`、`0252/A1-artifact`、`0256/A1-artifact`。
- 赋值：`strength_class = "computable"`。
- 依据：`0225`、`0226` 是 Bounded attack 卡，分别给出按对象、按一个族的有限判定；`0252` 明写要求尾计数的明确公式或可计算界；`0256` 要求 `d=4` 起的有限枚举与可复现证书。
- 结果：`accounts` 总数 90；`tasks.json` 中 `strength_class` 分布为 `computable` 33、`pi` 55、`Π⁰₂-hard` 2、`UNMEASURED` 160。

## 未做与下一步

- 剩余 160 张 `strength_account` 保持 `UNMEASURED`（主要是无陈述的 `DERIVED-01` 待登记卡、无明确强度证据的开放问题与待形式化卡）；后续如需继续，仍按逐卡证据原则另起批次。下一批按来源卷宗逐卡赋码，优先处理有明确复杂度/构造层级证据的卡。
- Batch 3 未纳入 `0218/A1-artifact`（数值外推与括号证书，非精确有限判定），继续保持 `UNMEASURED`；`0196/T1-recompute` 已在 Batch 5 按卡面的有限秩扫描判据赋 `computable`。
- feed 三册不包含 external 卡，因此 width 字段体现在 `tasks.json` 的 external 卡对象上；feed math/physics/falsification 的 width 仍为 `null`。

## 纪律

1. 只收有 `basis` 的赋值；没有证据就不进 `accounts`，保持 `UNMEASURED`。
2. `strength_account` 与 `width_class` 永不合成单一难度分；分类只是各账的读数。
3. 改源数据后必须重跑 `make_tasks.py`、`make_feed.py`，不手改生成物。