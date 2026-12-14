# ECOSYSTEM-MAP.md — 外部库存地图

> 用途：记录登记册外部「库存货架」的对接状态。每个条目（D 编号）说明：是谁的库存、
> 我们取了多少、以什么姿势取（只锚定 / 复制 / 提 PR）、当前债务。
> **本文件由 FC-PILOT 批（2026-12-05）新建**——此前 `docs/ECOSYSTEM-MAP` 不存在，
> 任务书 5.2 所述「更新 D1 条目」实为「新建并以 D1 作为首条」。此为登记事实，非笔误。

---

## D1 — Google DeepMind `formal-conjectures`

| 项 | 值 |
|---|---|
| 库存方 | `google-deepmind/formal-conjectures`（DeepMind 维护的数学猜想 Lean 4 形式化库） |
| 库存规模 | 快照内 797 个 `.lean` 文件；`FC100OpenSet1` 冻结子集 100 题 |
| License | Apache-2.0（blob `d645695673349e3947e8e5ae42332d0ac3164cd7`，11,358 B） |
| 快照锚 | tag `bench-v1-lean4.27.0` → commit `7a41db3d761324599812d6ca6cb6a9f311046dc7` |
| 凭证文件 | `docs/FORMAL-CONJECTURES-PROVENANCE.md`（四要素齐） |
| 选货标准 | `docs/FC-PILOT-SELECTION.md`（S1–S5 预注册，先于行文件落链） |
| **已迁移试点** | **10 行（ROW-2026-0117–ROW-2026-0126）** |
| 迁移姿势 | **只锚定，不复制**：不 clone 其仓进本册、不镜像目录、不向其提 PR；每行带 license 归因句 |
| 债务 | 每行 `d_deficit = 1`（Art.18：本册 `n_required=1`，Lean backend 登记 `n_supplied=0`）；Lean 后端未配给 |
| 债务可见性 | 每行 `proposition_registration.backend_declaration` 明挂，资格审查闸可见 |
| 状态 | 试点已入户；后端配给为 v0.4 工程项（日历项，非阻塞项） |

### D1 试点明细（10 行）

| 行 | 类目 | 源锚（@7a41db3d） |
|---|---|---|
| 0117 | ErdosProblems | `ErdosProblems/23.lean#L70-L79` |
| 0118 | ErdosProblems | `ErdosProblems/188.lean#L40-L46` |
| 0119 | ErdosProblems | `ErdosProblems/313.lean#L37-L44` |
| 0120 | Wikipedia | `Wikipedia/Gilbreath.lean#L37-L42` |
| 0121 | Wikipedia | `Wikipedia/EulerBrick.lean#L133-L142` |
| 0122 | Wikipedia | `Wikipedia/Grimm.lean#L29-L38` |
| 0123 | Wikipedia | `Wikipedia/Transcendental.lean#L81-L83` |
| 0124 | OEIS | `OEIS/308734.lean#L61-L63` |
| 0125 | GreensOpenProblems | `GreensOpenProblems/14.lean#L294-L295` |
| 0126 | WrittenOnTheWallII | `WrittenOnTheWallII/GraphConjecture316.lean#L31-L42` |

覆盖 5 个类目（≥3 ✅），含 3 条 Erdős 编号问题（S3 ✅）。

---

## D2 — Papex `papex.org/ai-claims`

| 项 | 值 |
|---|---|
| 库存方 | `papex.org/ai-claims`（AI 辅助主张追踪器） |
| 库存规模 | 页面读数 1,118 claims / 859 problems；Formal proof 141；With checks 67（2026-12-05 读） |
| 凭证文件 | `docs/TRACKER-PROVENANCE.md`（直读原文与读数） |
| 迁移姿势 | **只锚定，不复制**：不镜像其 claim 库，不向其提 PR |
| 取货 | 只取「字段名与免责句」作谱系对照：状态、AI involvement、模型名、Source last read；页面自述「Listing a claim is not a check by Papex; the status stays the source's.」 |
| 债务 | 无复制债；谱系债：它没有证书门/反驳形/闭合经济，不能当法院引用 |

## D3 — `graph-theory-AI/Graph-Theory-LLM-Proofs`

| 项 | 值 |
|---|---|
| 库存方 | GitHub `graph-theory-AI/Graph-Theory-LLM-Proofs`（LLM 图论证明/反例语料，Zenodo DOI 在册） |
| 库存规模 | 两轮：Sol 633 attacks / 77 claimed；Astra 563 / 45 claimed / 31 flagged；分 Reviewed 与 Awaiting review |
| 凭证文件 | `docs/TRACKER-PROVENANCE.md`（README 直读原文与两轮读数） |
| 迁移姿势 | **只锚定，不复制**：不镜像 `attacks/` 原始输出（其自述 unrefereed），不向其提 PR |
| 取货 | 取「对抗式裁判协议」与「已发表排除规则」作谱系对照；自述「formalization certifies the formal proposition, not its faithfulness to the paper's question」 |
| 债务 | 任务书「三档判词」转写与 README 实况不符，已在凭证文件登记；本册无同构三值裁决机，不得冒认 |

---

## 上游来源 — 单向指针（非库存条目）

本节不是 D 条目：D 条目是本仓要取货的外部**库存**，本节是本仓**回指**的上游文本。方向只有一个。

| 上游结论 | 本仓落点 | 方向 |
|---|---|---|
| 0C 定理 6 / 7 / 8：不可判定、需超系统归纳、系统内不可定义 | `registry/residue-taxonomy.json` 的 `NO_DECIDER` / `NO_META_RESOURCE` / `NO_EXPRESSION` | 仓库引论文 |
| 0C 定理 1、定理 9：合流与否要给出临界对，不是形容词 | `registry/confluence-scope.json` + `checker/confluence_gate.py` | 仓库引论文 |
| 0C 定理 10、命题 4：观测给出候选族边界，定位须另有来源 | `agent-physics-ledger` `docs/ROW-SCHEMA.md` 的 `correction_set` 槽（槽在物理仓，本仓只留指针） | 仓库引论文 |

约定：**方向只能是仓库引论文**。定理号不得进 schema 字段、不得充当任何一行的证据、不得反向作为"本仓已被论文背书"的凭据——论文不进本仓的裁决表，只在本节和相应 FINDING 里被点名。

## 地图维护约定

- 每条 D 条目必须指向一个 `docs/*-PROVENANCE.md` 类凭证文件；无凭证的条目视为空条目。
- 「迁移姿势」字段只有三种合法值：**只锚定** / **复制（须说明为何合法）** / **提 PR（须说明为何不违红线）**。
- 债务字段不得留空；无债写「无」，有债写明类别与可见位置。

---

*建档日期：2026-12-05（FC-PILOT 批）；D2/D3 追加：2026-12-05（反驳浪潮批第 3 件）*
*条目数：3（D 条目）；另有 1 节单向指针，不计入条目数*
