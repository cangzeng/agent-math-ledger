# 例外快照（派生件）

> **Derived-only**：由 `tools/exception_snapshot.py` 从 `data/exception-snapshot-input.json` 生成，请勿手改；当前读数 = pinned 输入 + 生成器字节。
>
> as_of: `2026-12-28T07:04:15Z`
> pinned input sha256: `08a894f35deac43b91be67ddf938b010accee38f9de7b30ff0709a9eaf0fcc01`
> generator sha256: `ac6a6ea8cde718792e2d75d8619fd7527d203a1a0647c16c7260ff82715e6403`
>
> 本页只读快照，不是门禁，不改变任何行状态、credit、demand、reservation 或定价；离线可复算：`python tools/exception_snapshot.py --root . --check`。

## 汇总

| 指标 | 数量 |
|---|---|
| 开放 PR 合计 | 9 |
| R1 可合并外部收据 | 6 |
| R2 检查/规则阻塞 | 1 |
| R3 密钥登记类 | 0 |
| R4 检查/合并状态待完成 | 0 |
| R5 草稿 PR | 0 |
| R6 合并冲突 | 1 |
| R7 合并保护阻塞 | 0 |
| R8 分支落后 | 0 |
| R9 外部分叉 CI 待批准 | 1 |
| 开放 issue 合计 | 8 |
| N1 锚点 issue | 1 |
| I1 待分诊 issue | 7 |
| D1 待登记候选 | 1 |
| D2 已替代草稿 | 1 |
| X1 已否决留档 | 1 |
| A0 已落行归档提案 | 3 |
| P0 其他提案文件 | 33 |
| BACKLOG 冻结项 | 7（已过触发日 6 / 外部触发 1） |
| OPEN-BOARD 引用漂移 | 4 / 4 |

## 1. 当前开放 PR（9 件）

| 类 | 条目 | 实测状态 | 阻塞/待办 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| R1 可合并外部收据 | math #129 `T2-ACT-ROW-2026-0002-D2: competing candidate definition (multicase env-binding) DRAFT_VALID` | open / MERGEABLE / CLEAN；draft-shape=COMPLETED/SUCCESS | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | math #143 `canons: canon-lf-v1 equivalence vectors and property gate` | open / MERGEABLE / CLEAN；gate=COMPLETED/SUCCESS | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R9 外部分叉 CI 待批准 | math #161 `ROW-2026-0196/T1-recompute — Table 4.1 的 C, epsilon, kappa, s0 数值与 s1 的数` | open / MERGEABLE / UNSTABLE；无 check-run；check-suite github-actions=COMPLETED/ACTION_REQUIRED×4 | 外部分叉 CI 待批准（check-suite action_required×4，无 check-run） | 登记官批准 fork workflow 后等待 CI 完成 + 判词 | 1 次批准 + 1 次 CI 复跑 + 判词 |
| R1 可合并外部收据 | math #162 `T2-ACT-ROW-2026-0204-T1-flow: three-branch long-term behavior contract for the Laplacian flow (tinitbig)` | open / MERGEABLE / CLEAN；draft-shape=COMPLETED/SUCCESS | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R2 检查/规则阻塞 | math #195 `math: ROW-2026-0304 S01 1e8-step megacheckpoint (CP-2 marginal_10x, 2026-12-28)` | open / MERGEABLE / UNSTABLE；lean-s2=COMPLETED/SKIPPED, method-gate=COMPLETED/FAILURE, pre-gate=COMPLETED/SUCCESS, structure=COMPLETED/SUCCESS | 失败检查：method-gate: FAILURE | 作者修复失败检查并重跑 CI；不属于 registrar 闭合 | 1 次作者改写 + 1 次 CI 复跑 |
| R6 合并冲突 | math #201 `feat: register 0209 split children C1 (T0) and C2 (T2)` | open / CONFLICTING / DIRTY；无 check | 合并冲突（mergeable=CONFLICTING, merge_state=DIRTY） | 作者解冲突并更新分支 + 判词 | 1 次解冲突 + 1 次判词 |
| R1 可合并外部收据 | physics #32 `phy: close PHY-0060 via independent external reproduction (2026-12-28)` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | physics #33 `phy: close PHY-0076 SG3 (CAPD pendulum s2(t=2) interval Taylor, 2026-12-28)` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | falsification #29 `fal: FAL-0030 threshold/probe receipt on clean 2026-12-28 snapshots` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |

## 2. 开放 issue（8 件）

| 类 | 条目 | 处理 | 代价 |
|---|---|---|---|
| N1 锚点 issue（Ledger effect: none） | math #5 `day-15 channel intervention: proposal P-0030 filed on Left to Solve (2026-12-12)` | 可选：保留为时间戳，或按锚点关闭 | 0 行状态影响 |
| I1 待分诊 issue | math #92 `[T2 bounty] ROW-2026-0001/O6 — 可重跑的检查器，或 k 个独立核验路径的结果记录` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #94 `[T2 bounty] ROW-2026-0196/T1-recompute — Table 4.1 的 C, epsilon, kappa, s0 数值与 s1 的数值上界` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #95 `[T2 bounty] ROW-2026-0197/T1-table — 三张例外轨道特征表及各类的 link 类枚举` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #96 `[T2 bounty] ROW-2026-0198/T1-search — charge 闭式与搜索盒 (order, dimension) 的有限数值界` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #120 `[Exam seats] initial named invitations — 2026-12-25` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #199 `[T0 runnable] ROW-2026-0209/C1-enumerate-2x2-box2 — Pruefer 2x2 enumeration calibration` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |
| I1 待分诊 issue | math #200 `[T2 research-definition] T2-ACT-ROW-2026-0209-C2-counterexample-certificate-verifier — counterexample certificate verifier contract` | 人工分诊 / 决定是否转为工作项 | 1 次分诊 |

## 3. 提案与草稿（39 个文件）

| 类 | 文件 | 实测状态 | 说明 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| D2 已替代草稿 | `proposals/DRAFT-A1-prime-cap-set-f3-8.json` | DRAFT_FOR_REGISTRAR | 正式行已存在：ROW-2026-0398；命中行：ROW-2026-0398 | 标 retired / 移入归档（不改正式行） | 1 次文件归档处置 |
| D1 待登记候选 | `proposals/DRAFT-B1-prime-schur-s6.json` | DRAFT_FOR_REGISTRAR | 仍是 DRAFT，未写 rows/，无正式 row_id | 由 registrar 登记正式行后，才可进 program / 收据链路 | 1 次正式行登记；随后 checker 入 pre-gate |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0002-D1-decisive-cert-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0002-D2-repro-consensus-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0002-D2.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0004-F-unified-encoding-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0005-Pi1-tot-pi2-cert-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0005-U1-repro-verifier-envhash-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0007-Pi-decisive-reduction-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0010-L2-excl-unbounded-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0010-L2-excl-unbounded.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0015-L2-excl-rigidity-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0015-L2-excl-rigidity.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0199-T1-reprove-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0199-T1-reprove.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0200-T1-recompute-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0200-T1-recompute.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0201-T1-construct-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0201-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0203-T1-classify-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0203-T1-classify.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0204-T1-flow.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0205-T1-construct-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0205-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0206-T1-construct-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0206-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0207-T1-prove-hong9great.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0207-T1-prove.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0209-T1-search-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0209-T1-search.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0212-T1-construct-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0212-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| X1 已否决留档 | `proposals/REJECTED-D1-muon-g-2.json` | REJECTED_DRAFT | 不是债务 | 保留留档 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0130.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0131.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0132.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| P0 其他提案文件 | `proposals/split-0209-t1-search-oliver-chain.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/split-0209-t1-search-staged-tinitbig.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/split-ROW-2026-0209-T1-search.json` | - | 非 DRAFT/REJECTED，需人工核对；命中行：ROW-2026-0209 | 人工核对 | 1 次分诊 |

## 4. 锚点、状态漂移与冻结包

| 类 | 条目 | 实测 | 处理 |
|---|---|---|---|
| N1 锚点 issues | math #5 | 见 §2；`Ledger effect: none` | 可选：保留时间戳或关闭；0 行影响 |
| M1 快照漂移 | `docs/OPEN-BOARD-2026-12-24.md` | 已不再 open 的引用：math #55 (closed), math #63 (closed), math #64 (closed), falsification #17 (closed) | 本页取代其“当前队列”读数；旧页不改写 |
| P1 冻结 backlog | `docs/BACKLOG.md` | 共 7 条；已过触发日 6 条；外部触发 1 条 | 解除冻结须另行决定，本页不自动开工 |

### OPEN-BOARD 引用漂移明细

| 引用 | 当前状态 | merged_at | 漂移 |
|---|---|---|---|
| math cangzeng/agent-math-ledger #55 | closed | 2026-12-24T04:27:59Z | YES |
| math cangzeng/agent-math-ledger #63 | closed | 2026-12-24T04:40:18Z | YES |
| math cangzeng/agent-math-ledger #64 | closed | 2026-12-24T04:40:18Z | YES |
| falsification cangzeng/falsification-ledger #17 | closed | 2026-12-24T04:29:55Z | YES |

## 5. 口径

- `as_of` 取 pinned 输入采集时间；本页中的数量、分类、代价与漂移全部由生成器重算，没有手填计数。
- 遇到无法分类的开放 PR，生成器以 `E-UNCLASSIFIED` 非零退出，不静默漏项；未知形态必须先在生成器规则表中显式建档。
- 本页不构成行闭合、信用、需求、预留或定价变更；下一质量里程碑仍是首次真实对抗触发（真实拆解提案进入 `decomposition_check`，或 lane 越权被 DP2 拒绝），在那之前质量状态为 INTERNAL_ONLY / 未经外部触发。

