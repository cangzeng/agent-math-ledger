# TRACKER-PROVENANCE.md — 两个现存同类追踪器的凭证

> 读取时刻：2026-12-05 16:42–16:46 CST。读取方式：网页直读（WebFetch），不是任务书转述。
> 用途：给 `docs/ECOSYSTEM-MAP.md` 的 D2/D3 条目提供凭证文件（地图维护约定要求）。

## D2 — Papex `papex.org/ai-claims`

- 页面自述逐字：「AI-assisted claims on open problems as their sources state them, and who has checked what.」
- 关键免责逐字：「Claims as their sources state them. **Listing a claim is not a check by Papex; the status stays the source's.**」
- 规模（页面当时读数）：1,118 claims on 859 problems；Formal proof 141；With checks 67；Revised or withdrawn 15；Last 7 days 105；Updated 05 Dec 2026。
- 单格示例字段：日期、claim 类型（Disproof / Proof / Partial result）、问题名、声称者/模型名、Lean 4 proof 链接、re-run / review 计数、AI involvement 段、Note 段。
- 判读：它记录「来源怎么说、谁核过什么」，但**状态归源**，自己不出证书、不跑反驳形、不做闭合经济。
- 与本册关系：同族（户口/追踪），非同构（无证书门、无 `d_deficit`、无 `state_transition` 闸）。任务书说「追踪器不是法院」成立，且页面原文比任务书说得更硬。

## D3 — `graph-theory-AI/Graph-Theory-LLM-Proofs`

- README 逐字：「Proofs or counterexamples produced by a language model for open problem from the graph-conjectures catalogue.」
- 分区：`Reviewed results`（「have been read and checked by human mathematicians」）与 `Results awaiting human review`；后者再按 Colouring/covering/flows、Extremal/structural、Geometry/topology/games、Additive combinatorics 分栏。
- 评审协议逐字：「Each claim was refereed by an independent agent told to assume the writeup wrong: re-derive every step, fetch and check every cited theorem, brute-force every finite construction, and search for prior art.」
- 两轮数据：2026-08–09 GPT-5.6 Sol（633 attacks / 77 claimed proofs or counterexamples /  refereed by Claude Fable，16 notes）；2026-09 GPT-6 Astra（563 / 45 / 31 flagged publishable，20 notes，**Astra claims are not yet reviewed**）。
- 诚实句逐字：「A formalization certifies the formal proposition, not its faithfulness to the paper's question. For notes still awaiting review, formalization does not replace a human reader.」
- 任务书说它是「三档判词（disproved yes/no＋文献已否证追踪）的同族」——**转写不精确**：README 实况是「Reviewed / Awaiting review」两主档＋已发表优先权的排除规则（「Claims the referee found already published are excluded from the tables above」），不是三值裁决机。本条按 README 原文登记，任务书错误在此留痕。
- 与本册关系：同族（对抗式评审、可机判构造、优先权排除），但**没有**本册的行状态机、证书类与后端作用域表；其 `attacks/` 原始输出自述为「unrefereed model output」。

## 诚实边界

- 本凭证只证「直读到了这些页面并记下原文」，不证其数学结论正确，也不证页面未来不更新。
- 两条目均按「只锚定，不复制」处理：不镜像其数据进本册，不向其提 PR。
