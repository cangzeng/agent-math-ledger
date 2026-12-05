# KAC-DISAMBIGUATION.md — 两个 Kac 对象的永久消歧 + 采矿库存

> 状态：冻结 2026-12-05（Kac v2 第 2 联）。性质：消歧节是**引用纪律**，采矿库存是**收据形新题**；两者都不改变任何行的证书状态。
> 红线：两个 Kac **永不共用一句描述**。任何文书引用其一必须带本节的完整限定语，禁止只写"Kac 猜想"。

---

## 1. 消歧节：两个不同的数学对象

### 对象 A —— 1983 Kac 猜想（讲义猜想 6/7/8）

- **出处**：V. G. Kac, 1983 Montecatini 讲义 §1.16；猜想 6（有理轨道）、7（轨道数）、8（商作用等价）。
- **当前状态**：2026-11-30 一篇预印本声称给出三个反例（q6/q7/q8），本册以 **ROW-2026-0127** 登记该否证事件，状态 `SUSPENDED`，待 GAP 独立复算。**本行不认领这些猜想，也不背书否证结论。**
- **锚**：`hexagonmath.org/abs/2611.01446v1`（v1, 2026-11-30）。注意 arXiv 同号 `2611.01446` 是一篇无关 AI 智能体论文（I-PTC），**不是**本文。
- **限定语模板**：`1983 Kac 讲义猜想 6/7/8（ orbits / orbit-counts / quotient-equivalence，见 ROW-2026-0127 ）`

### 对象 B —— 1982 Kac 多项式（Kac polynomial / quiver orbit counts）

- **出处**：V. G. Kac, *Infinite root systems, representations of graphs and invariant theory*, Inventiones Mathematicae 56 (1980), 57–92；轨道计数多项式在 1982 年系列中成形。
- **当前状态**：Hausel (2008) 已证明相关正性/计数主张；本册 **ROW-2026-0037**（NI-03）登记的是"广义 Kronecker 箭图在 F_q 阶梯上验 Kac 多项式轨道计数 α(N) ≥ cN² 对 β(N)=O(log N)"，连同零星群 p-局部融合系统抽取。状态 `SUSPENDED`。
- **与对象 A 的关系**：**无**。对象 B 是被证明的多项式计数工具，对象 A 是被否证的三个具体猜想；共享作者姓氏，不共享任何陈述、证明或反例。引用 ROW-0037 时禁止写"Kac 猜想"三个字。
- **限定语模板**：`1982 Kac 多项式 / quiver orbit counts（见 ROW-2026-0037, NI-03）`

### 禁止混用示例

| 错误写法 | 为什么错 |
|---|---|
| "Kac 猜想被否证，所以 ROW-0037 无效" | 把对象 A 的否证错误传播到对象 B；两者无关 |
| "Kac 多项式反例" | 对象 B 已证，无反例；对象 A 才有反例 |
| "arXiv 2611.01446 的 Kac 反驳" | 该 arXiv 号是无关 AI 论文；反驳在 hexagonmath |

---

## 2. 采矿库存条目（新增）

### MINING-KAC-GAP-01: 复算 Kac 反例构造（GAP）

- **类型**：TIER-1 computable receipt（收据形新题，不依赖任何未定义对象，可独立执行）。
- **来源**：ROW-2026-0127 的 `object_registration.quoted_findings`，逐字取自 hexagonmath PDF（35 页，2026-12-05 15:35 读取）。
- **任务**：用 GAP 4 独立复算三处反例——
  1. q6：对素数 p ≥ 5，构造 G=A_p 作用于 V={x∈F_q^p : Σx_i=0}（dim V=p−1），核对 `#(V⁰/A_p)=2` 与 `#((V*)⁰/A_p)=p+1`；
  2. q7：复算 G={N(u)D(r,s)}⊂GL₃ 的轨道计数 `#(G\V)=5` / `#(G\V*)=6`（dim 3, char p>3），核对取 S=1 时的 Levi 因子断言；
  3. q8：构造 dim V=9 的例子，核对 G/Ru(G)≅R 在 V/Ru(G) 与 V*/Ru(G) 上的诱导作用在任何抽象自同构下都不等价。
- **收据形状**：每处一段 GAP 脚本 + 输出计数 + 执行者 `closure_actor`；成功则写回 ROW-0127 的 state_transition（需先解决 d_deficit=1 的 GAP backend 挂账），失败则产出负信息收据（GAP 失败截面）并登记为 ROW-0127 的 `FALSIFIED` 分支。
- **触发**：`ROW-2026-0127` 状态变为 `SUSPENDED` 且 `protocol_slots.missing` 含 "priority: 反例构造的独立复算" 时即可开采。
- **上架日期**：2026-12-05（Kac v2 第 2 联）。
- **边界**：本条目是库存，不是判词；开采结果不自动改变 ROW-0037（对象 B）的任何状态。

---

## 3. 诚实边界

- 本消歧文档只证"两个对象不同"，不证对象 A 的反例正确与否——那要等 GAP 复算。
- 采矿库存条目只是"可开采"的登记，不承诺 GAP backend 已就绪：ROW-0127 的 `d_deficit=1`（Art.18）仍然挂账。
- 来源声明照抄 hexagonmath 页面原文（"Primarily AI-generated text" / "Human understanding: no parts" / CC BY 4.0 / provenance 点名 GPT-6 Pro）；任务书 v2 给的三处字段转写在原文中不存在，已在 ROW-0127 history 中 append-only 更正。

---

## 4. 2026 反驳浪潮节（NI 矿仓新增，2026-12-05）

> 性质：矿仓（可开采库存），不是判词。**只有 5 行做过源直读**（0127–0131）；其余为任务书转述，未逐条核源，按 L1 以下处理。任务书本身已抓出 4 处转写错误，见 `REFUTATION-WAVE-SOURCE-VERIFICATION.md` §2。

### 4.1 事件总表（12 事件，源层级标记）

| # | 事件 | 日期 | 否证方 | 验证层级（按本册读数） | 源状态 |
|---|---|---|---|---|---|
| 1 | Erdős 单位距离（1946，80 年） | 05-20（二手日期） | OpenAI 内部模型 | 九位数学家人工验＋Sawin δ=0.014＋Lean 链接（未逐字核仓库） | 0128 直读官方页 |
| 2 | Erdős #397/#728/#729 | 01 月 | GPT-5.2＋Aristotle | Tao 确认、站点标 DISPROVED (LEAN) | 未直读（任务书转述） |
| 3 | Jacobian（n≥3） | 07-20 | Claude Fable 5（Alpöge 推文） | 社交媒体＋他人解释；无 arXiv、无同行评审 | 0132 直读转载＋百科 |
| 4 | Kaplansky 零因子 | 09-23 / 10-10 | OpenAI | Lean 主结果＋Toledo 用 Lean kernel/nanoda 独立复核 | 0129 直读 |
| 5 | List Total 染色 | 09-29 / 10-09 | Noel＋ChatGPT 6 Astra Ultra | 作者核验；20 顶点图；Python 穷举 PASS，GAP 后端未供 | 0130 直读＋机算收据 |
| 6 | Partial List 染色 | 09-20 | 同上 | 作者核验；14 顶点图；Python 穷举 PASS，GAP 后端未供 | 0131 直读＋机算收据 |
| 7 | Houdaigoui–Kawarabayashi（可定向面） | 11-27 | Alec Shelley＋Codex/Fable | 声明级 | 未直读 |
| 8 | YTD 猜想（K-多稳五fold） | 08-19 | GPT-5.6-sol＋Fable 5 | 预印本在审 | 未直读 |
| 9 | Connes 刚性＋Grothendieck | 08-01 | OpenAI Astra | Lean 零 sorry；有更正插曲 | 未直读；**批次二候选，不注册** |
| 10 | 环双覆盖猜想（被证明） | 07 月 | LLM | 完整提示词＋Lean | 未直读；非否证事件 |
| 11 | Kac 6/7/8 | 11-30 | GPT-6 Pro | 待复算 | 0127 直读 |
| 12 | 九个 Erdős 问题（AlphaProof Nexus，353 中解 9） | 05-21 | DeepMind | LLM-Lean 自主循环＋人审 | 未直读 |

### 4.2 两个同类的观察记录（直读，不是任务书转述）

凭证：`docs/TRACKER-PROVENANCE.md`（Papex `papex.org/ai-claims`、GitHub `graph-theory-AI/Graph-Theory-LLM-Proofs`，2026-12-05 16:42–16:46 直读）。

- **Papex**：页面原文「Listing a claim is not a check by Papex; the status stays the source's.」——它有状态、AI involvement、模型名、Source last read，规模 1,118 claims / 859 problems，但**状态归源**。它是追踪器不是法院：没有证书门、没有反驳形、没有闭合经济。我们的先存兄弟姐妹，差异化在「受理→复算→翻状态」那一段。
- **Graph-Theory-LLM-Proofs**：README 有 `Reviewed results` / `Results awaiting human review` 两主档，对抗式裁判协议逐字要求「assume the writeup wrong ... brute-force every finite construction」，并把「已被发表」的主张排除出表。它自述「A formalization certifies the formal proposition, not its faithfulness to the paper's question.」——同族但**没有**行状态机、证书类与后端作用域表。任务书称其「三档判词」与 README 实况不符，已留痕。
- **差异化结论**：本册的独门不是「记录更多」，而是三件它俩都没有的东西：证书门（`settlement_certificate_class`）、反驳形（`refutation_shape`）、闭合经济（`d_deficit` + Art.18 后端闸）。追不上就追不上，别把追踪器读成法院。

### 4.3 开采条目（新增，不自动触发）

- `MINING-WAVE-2026-COMPUTE-01`：以 `docs/REFUTATION-WAVE-COMPUTATIONAL-RECEIPT.md` 的两个 canonical sha 为输入钉子，在有 GAP 4.13 的机器上重跑 0130/0131；或向 Art.18.2 提交「Python exhaustive」后端登记提案。触发后可能影响两行状态，但**不在本批自动翻状态**。
- `MINING-WAVE-2026-TIER-01`：对 #1/#4/#9 三个 Lean 层做源→仓库逐字核对（本批只核到官方页与二手），输出证明仓库实体 existence receipt。
- `MINING-WAVE-2026-CANDIDATE-01`：Connes 批（含更正插曲）保持批次二候选，本批**零注册**（封顶纪律）。

### 4.4 边界

- 总表中「未直读」的事件只算线索，不算本册证据；不得据写入行。
- 本节能改变的是库存与谱系，不是任何行的证书状态；0127–0132 六行仍全部 `SUSPENDED`。
