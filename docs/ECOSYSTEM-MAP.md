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

## 地图维护约定

- 每条 D 条目必须指向一个 `docs/*-PROVENANCE.md` 类凭证文件；无凭证的条目视为空条目。
- 「迁移姿势」字段只有三种合法值：**只锚定** / **复制（须说明为何合法）** / **提 PR（须说明为何不违红线）**。
- 债务字段不得留空；无债写「无」，有债写明类别与可见位置。

---

*建档日期：2026-12-05（FC-PILOT 批）*
*条目数：1*
