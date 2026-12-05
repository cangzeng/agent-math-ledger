# REFUTATION-WAVE-SOURCE-VERIFICATION.md — 2026 反驳浪潮批源核实表

> 性质：红线①（先读源再写字段）的执行证据。任务书表格本身是转述，本表逐条直取原始来源核对；**凡与任务书不符者，以源为准，任务书错误在此登记**。
> 核实时刻：2026-12-05 16:10–16:20 CST。核实人：registrar（agent）。

## 1. 五行逐条核实结果

| 目标行 | 任务书说法 | 源核实结果 | 源 |
|---|---|---|---|
| 0128 | Erdős 单位距离，05-20，OpenAI 内部模型，9 位数学家（含 Gowers）＋Sawin 显式指数＋Lean | **基本一致**：OpenAI 官方页确认 1946 提出、内部通用推理模型、外部数学家核查、Sawin 精化 **δ=0.014**。但"05-20"来自二手（百度百科/新闻），OpenAI 官方页未给日期；"九位数学家"见百度百科与腾讯新闻（Gowers/Tsimerman/Alon/Shankar 等）。**Lean 形式化**：官方页有"证明可在此处查看"链接，但**本次未逐字核到 Lean 仓库**——按 L1 partial 登记，不得写"Lean 已形式化"为已核实事实 | openai.com/zh-Hans-CN/index/model-disproves-discrete-geometry-conjecture/（直读） |
| 0129 | Kaplansky，09 月，OpenAI，Lean 主结果公开 | **部分不符**：源（awesome-ai-proofs + MathWorld）给出精确日期 **2026-09-23**（OpenAI  preprint），Lean 形式化自评、**Toledo 2026-10-10 用 Lean kernel + nanoda 独立复核**（MathWorld 载）。任务书"09 月"太粗、"Lean 已公开"漏掉独立复核证据——本行按源写两个日期与复核层级 | github.com/subroy13/awesome-ai-proofs/.../a-torsion-free-group-algebra-with-zero-divisors.md + mathworld.wolfram.com/KaplanskyZeroDivisorConjecture.html（直读） |
| 0130 | List Total 染色，20 顶点，ChatGPT 6 Astra Ultra | **基本相符但归属链缺一环**：arXiv **2609.38417**（Noel, v1 09-29 / v2 10-09）摘要只说"cubic graph, χ''=4, χ''_ℓ=5, ChatGPT 6 Astra Ultra discovered with little input"——**20 顶点数字来自后续论文 arXiv 2611.37707**（Cames van Batenburg 等）明确"Noel's cubic graph of order 20"。两篇都直读过 | arxiv.org/abs/2609.38417 + arxiv.org/abs/2611.37707（摘要直读） |
| 0131 | Partial List 染色，14 顶点，Same AI | **相符**：arXiv 2609.23291（Noel, 09-20）摘要逐字："14 vertices, list chromatic number 3, 2-list assignment, at most 9 vertices"；AI 声明逐字 "discovered and fully verified by ChatGPT 6 Astra Ultra after some persistent prompting, but almost no mathematical input, from the author" | arxiv.org/abs/2609.23291（直读） |
| 0132 | Jacobian，07 月，Claude Fable 5（Alpöge 发推），仅社交媒体 | **相符但日期精确化**：源给出 **2026-07-20**（推特原文经 technews.tw 逐字转载），Alpöge 为 Anthropic 研究员/哈佛数学家，反例为三分量多项式映射 C³→C³，公开计算验证 jacobian=-2 与三点同像；**无 arXiv 预印本、无同行评审**（百度百科明确）。任务书"07 月"太粗 | technews.tw/2026/07/21/jacobian-conjecture-claude-math-problem/ + baike.baidu.com/item/雅可比猜想（直读） |

## 2. 任务书转写错误登记（本批累计 4 处）

1. **#5/#6 顶点数归属混淆**：任务书把 20 顶点与 14 顶点并列写成两篇同源，实为 **List Total（2609.38417，20 顶点经 2611.37707 确认）** 与 **Partial List（2609.23291，14 顶点）** 两篇不同论文。
2. **"OpenAI/Kaplansky 09 月"**：源给 09-23 preprint + 10-10 Toledo 独立复核，只写"09 月"丢失复核层级。
3. **"Erdős 05-20"**：OpenAI 官方页无日期，该日期来自二手；登记时必须标 date_source=secondary。
4. **"Jacobian 07 月"**：源给 07-20 推文，且明确无 arXiv/无同行评审——"最低级"标签成立，但必须逐字写清 verification tier。

## 3. 第 2 件前提核实（显式图表示）

- **0131 / Partial List（2609.23291）**：PDF 正文 §2 给出**完全显式构造**：4 个不交三角形 T₁..T₄（各取一 private vertex），2 个非邻接 terminal s₁,s₂，terminal 连到每个 Ti 的非私有顶点；L(s₁)={1,2}, L(s₂)={3,4}, T₁={1,3}, T₂={1,4}, T₃={2,3}, T₄={2,4}。→ **可机判，允许 GAP 穷举**。
- **0130 / List Total（2609.38417）**：PDF 正文 §2 给出**完全显式构造**：4 份 K₂,₃ (B₁..B₄)，私有顶点 aᵢ,bᵢ，终端 v_{i,j}，跨块边 v_{i,j}--v_{j,i}；合计 20 顶点、cubic、simple；House of Graphs #27005。→ **可机判，允许 GAP 穷举**。
- **结论**：源给了显式图表示（不是只在 Figure 图片里），第 2 件的硬前提满足；若后续机判发现构造歧义，按任务书红线停止翻状态、保持 SUSPENDED。

## 4. 诚实边界

- 本表只证"读到了源、源里写了什么"，不证源本身的数学结论为真——那要等 GAP 穷举（0130/0131）或外部复核（0128/0129）。
- 0128 的"Lean 形式化"本次未核到仓库实体，按 L1 处理，不写成已验证。
