# v0.4 证明次序层草案（待签，不改 v0.3）

状态：**提案，等待签。** `docs/RULEBOOK-v0.3.md` 不修改；本文件只登记从 15 篇《证明的次序》论文抽出的增量字段与纪律，供下一次冻结版本使用。

来源锚点（主文档核对：A-F 6 篇 + A_07…A15 9 篇）：
- A_08 定义 3.1 / 定理 A / 定义 4.1：陈述/内核/论证三层与判据契约。
- A_12 五道边界、三型判据、降级规则。
- A_10 三量记账；A_15 定理 A/B/D：见证宽度与有限窗口限制。
- A_13、D：语法压缩 vs 信息压缩、证明对象与文本/商结构。
- E、F、A_11：保守性、前提归因、翻译开销、载体/次序/强度度量。
- A、B、C、A_07：判据强度标定、构造性型层级、可类型化与长度账分离。

## 1. 字段预算（新增字段封顶 10 个）

`criterion_type`、`decision_values`、`stop_rule`、`human_entry_point`、`downgrade`、`computation_due`、`last_computed`、`strength_account`、`width_class`、`escalation`。

其中前 7 个已进入 `data/machine-guardedness.json` v2；后 3 个只对卡面/外部卡/升格检查开放，不修改冻结 row 顶层字段。

## 2. 三行草案（待签）

1. **闭合按语句层计价，证明绕道不付。** 受理由语句层下确界（`α_min` 类读数）计价；证明文本/构造绕道的额外长度记入长度账，不得包装成更强定理。依据：A_11 构造强度序数度量与共尾谱；A_10 三量记账；A_07 长度账不可统一换算。
2. **三账禁合成，跨账引用须显式换算。** 前提账（tier/权重）、长度账（ETA / t_seconds）、构造强度账（层/复杂度类）分列；禁止生成单一难度总分；跨账引用未写换算环节即视为类型错误。依据：A_13 定理 C（语法压缩/信息压缩分离）；A_14 定理 A（不交通用合成）；A_07 定理 E（长度账三层不可换算）。
3. **读数与状态分层，状态升格须两条件。** 自跑读数可以随时记入，但状态升格（`escalation: status`）须同时满足：依赖集为声明标准件（stdlib-only）且存在外部锚（第三方重跑/公开可核验重跑）；不满足只能记 `undetermined-pending-external`。依据：A_08 定理 A 的失效正交性与判据契约。

## 3. 卡面三栏（增量，不改旧行）

- `premise_account`：沿用现有 `provenance_tier` / `closure_admissible` / 权重信息。
- `length_account`：沿用 `t_seconds` / `eta_minutes`。
- `strength_account`：枚举初值 `{computable, Δ⁰₂-limit, Π⁰₂-hard, pi, UNMEASURED}`；当前没有独立构造强度读数的卡诚实写 `UNMEASURED`。
- `width_class`：`finite | aleph0 | continuum | null`；仅外部卡/恒等式形卡需要按族填写，其余写 `null` 表示不适用。
- 禁止字段 `*score*` / `*composite*`；不得用几何平均等合成前提、长度、强度三账。

## 4. 升格与撤回

- `data/withdrawals.json`：只收带公开 link 的撤回/改判记录；没有 link 的保留在 `iteration-registry.json` 的 `excluded_claims`，不补造链接。
- `data/machine-guardedness.json`：每条新增 `computation_due` / `last_computed`，未复算的进入审计债务清单，不伪装成绿。
- `tools/escalation_check.py`：只读检查 run-proof 收据是否满足“标准件 + 外部锚”两条件；不修改收据。

## 5. 文档级规则（不进 CI schema）

- `docs/CHANNEL-PRESERVATION.md`：通道保类表。
- `docs/PROOF-RELEVANCE.md`：单 checker 闭合（命题）与双 examiner 对象（集合）的幂等规则。
- `docs/STRENGTH-LABELS.md`：门的强度标签与守恒检查纪律；记分板不打印“总强度”。