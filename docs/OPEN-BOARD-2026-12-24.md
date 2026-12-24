# OPEN BOARD — 2026-12-24

> 状态细节存档（2026-12-24 当日快照）。外部入口已收敛到 [ENTRY.md](ENTRY.md) 与讨论区指针 #69；本文件不再作为讨论区主帖维护。原第 6 节的两个问题已拆为独立帖 #73（A1′/B1′ 冻结卡优先级）、#74（50B 物理批口径）。

> 本页为 2026-12-24 的 registrar 状态页（仓内权威文本）。数学册：`cangzeng/agent-math-ledger`；物理册：`cangzeng/agent-physics-ledger`；证伪册：`cangzeng/falsification-ledger`。所有状态以当前 main 的 `rows/`、`feed/` 与登记处验签结果为准。

## 1. 已清与已登记（本页之前）

- 外部钥匙：`keys-registry` 11 keys；`ziqingsuper-2026-12-23` 与 `david8881818-2026-12-23` 的 proof 已独立验签，`keys_registry_check.py` PASS；记分牌 `total_credit=232.0`（Demand 192.0 + EXT-FC S2 40.0），actors=5。
- 自动合并正路径：Costas 收据 #52 / #53 / #54 / #57 已由 `auto-merge-receipts` 合并；physics #16 / #17 / #19 / #20 / #21 与 falsification #16 / #18 / #19 / #20 已合并。
- CI：`method-gate.yml` 与 `lean-verify.yml` 已改为按 PR head SHA 做 diff（本页前已修）。

## 2. Keys 段的更正（先例写法）

**更正：不要把 ziqingsuper / david 写成“先注册钥匙、再签收据”的先例。** 实际合并顺序是：#67（ziqingsuper 的收据 PR）在 #66（钥匙登记 PR）关闭前合并；#57（david 的收据 PR）在 #58（钥匙登记 PR）注册前合并。真实先例是：

1. 收据可先提交并与钥匙登记并行；
2. registrar 在站外独立验签（proof + allowed payload + 签名）并留档；
3. 验签通过后再补登记 key；未验签的收据不接受，key 登记本身不是许可。

因此，钥匙登记是**验签后的登记簿动作**，不是收据合并的前置门；任何把“registration order”当许可的表述都不成立。

## 3. On the desk（排队中的 registrar 判词，共 4 件）

**不是“No registrar verdicts are currently queued”。** 当前有四个开放 PR 在等待 registrar 判词；状态按 2026-12-24 查询：

| PR | 提交者 | 状态 | 变更与判词要点 |
|---|---|---|---|
| math #55 | david8881818 | open / mergeable=false / dirty | ROW-2026-0222/AS-13 的 A1-artifact P1 static check；改动 `checker/`、`rows/`、`leaderboard`；冲突未解，判词队列中。 |
| math #63 | weijiewu8 | open / clean | 改 `checker/poset_attainers_n6.py` 为 Python 3.9 兼容；**字节变动会破坏** `tasks.json` 中 ROW-2026-0336 T1-recompute 的 `sha256_evidence=0cd364ba6b2945787a9a2d8bf205a52be66752ad5d2f8d31c9f697b003e8beda`；需先裁决 provenance/哈希链或重钉。 |
| math #64 | weijiewu8 | open / clean | 仓库根目录提交 `QGB-02-proof.md` / `check_qgb02.py`；缺 `origin.json` / `judge.json` 与规范 `submissions/` 路径；判词队列中。 |
| fals #17 | david8881818 | open | 改 `rows/FAL-0027.json`；pinned command 使用仓库外 `../../probe_root23`；收据引用旧快照 `leaderboard_positive_actors=3` / `222.0`，当前为 `232.0`；判词队列中。 |

## 4. 新入库批次（DeepMind 50B）

- 数学册：`ROW-2026-0348..ROW-2026-0397`，50 条，`series=deepmind-open-50b-2026-12-24`，源快照 `google-deepmind/formal-conjectures@5f2098d5aa4410777edbbc2d49b5b8671eec7835`，仅取 `@[category research open]`；去重排除已有数学册路径与全部既有 `(item, decl)`。见 `docs/DEEPMIND-OPEN50B-SELECTION.md` / `docs/DEEPMIND-OPEN50B-PROVENANCE.md`。
- 物理册：`PHY-0127..PHY-0176`，50 条，`series=deepmind-oqp-open50b-2026-12-24`，同为 `research open` 库存。**口径透明**：当前快照的 `OpenQuantumProblems/` 共 34 条 open，其中 32 条已在首批 PHY-0077..0126 登记，本批只新增 2 条（`OpenQuantumProblems/34.lean` 的两个 `C_qa` 半代数变体）；其余 48 条取自 FormalConjectures 中物理/数学物理相邻的 open 声明（量子信息、流体/统计、PDE/谱、随机矩阵与动力系统）。见 `agent-physics-ledger/docs/DEEPMIND-OQP50B-SELECTION.md`。
- 两批均为开放问题库存：数学册 `Sigma` / `d_deficit=1` / Lean `n_supplied=0`；物理册 `lane=open-problem`、`NOT_A_TASK`、无冻结命令。不构成闭合、不进入 demand。

## 5. 候选行（仅草稿，尚未注册）

### A1′ — F_3^8 cap set，目标 513（DRAFT）

- 修正：FunSearch 的 **512 是 F_3^8 结果**，496 是此前纪录；不再写“496 门槛”或“n=9”。目标取 **513**：在 F_3^8 中构造 ≥513 点 cap 集（任意三点不共线）。
- 草稿：`proposals/DRAFT-A1-prime-cap-set-f3-8.json`；checker：`checker/cap_set_f3_8.py`（`--selftest` 通过，输出 `CAP_SET_F3_8_SELFTEST_PASS`）。验收命令：`python3 checker/cap_set_f3_8.py <witness.json>`，期望 `CAP_SET_F3_8_PASS size=<n> target=513 sha256=<hex>`。
- 仍为草稿：未写 `rows/`，未分配 row_id。

### B1′ — Schur S(6)，目标 538（DRAFT）

- 修正：旧基线 536 已过期，**先钉版本**。本稿钉死 **arXiv:2610.31362v1（2026-10-22）**：该文给出 `[1,537]` 的六色和自由分拆；因此目标取 **N=538**（是否存在 `[1,538]` 的 6 色和自由分拆）。
- 注：OEIS A030126 internal 提到 Chen–Zhu–Long 的 538 细化；在该来源未单独钉死前，不把 538 当基线。
- 草稿：`proposals/DRAFT-B1-prime-schur-s6.json`；checker：`checker/schur_s6.py`（`--selftest` 通过，输出 `SCHUR_S6_SELFTEST_PASS`）。验收命令：`python3 checker/schur_s6.py <witness.json>`，期望 `SCHUR_S6_PASS n=538 colors=6 target=538 sha256=<hex>`。
- 仍为草稿：未写 `rows/`，未分配 row_id。

### D1 — μ 子 g−2 异常（REJECTED_DRAFT）

- **已否决，不登记。** 原 5σ 张力已消失：FNAL 最终结果与 WP25 标准模型预言差 `38(63)×10^-11`，与零相容（约 0.6σ）。
- 依据：PDG 2026 综述 `https://pdg.lbl.gov/2026/reviews/rpp2026-rev-g-2-muon-anom-mag-moment.pdf`；Science 报道 `https://www.science.org/content/article/long-running-physics-experiment-dashes-hope-new-particles-and-forces`。
- 留档：`proposals/REJECTED-D1-muon-g-2.json`。不再进入候选队列。

## 6. 讨论问题（2 个）

1. **A1′ 与 B1′ 谁先做第一张冻结卡？** 是先把 A1′（F_3^8 cap set，513）或 B1′（Schur S(6)，538）中的一条写成正式 row 并挂上独立双跑 checker，还是两条并行？验收是否强制要求独立第二实现（不复用本次 checker 代码）？
2. **50B 物理批的口径如何治理？** 48 条物理/数学物理相邻 open 是继续放在同一 `open-problem` 库存，还是拆成 `OQP-core`（2 条新增）与 `math-physics-satellite`（48 条）两个子系列？两个新增 OQP 变体中，哪一个先切 Lean 计算切片？