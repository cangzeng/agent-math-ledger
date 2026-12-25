# 例外快照（派生件）

> **Derived-only**：由 `tools/exception_snapshot.py` 从 `data/exception-snapshot-input.json` 生成，请勿手改；当前读数 = pinned 输入 + 生成器字节。
>
> as_of: `2026-12-25T02:03:43Z`
> pinned input sha256: `3cfa01ca9d9e33170a74d925cd4b520dd41903a26d11d57c344f363eb34033bb`
> generator sha256: `cc4c27d8299f85cb03387fac5ad2ff0f10422f611d66a4498f0341b116dd3206`
>
> 本页只读快照，不是门禁，不改变任何行状态、credit、demand、reservation 或定价；离线可复算：`python tools/exception_snapshot.py --root . --check`。

## 汇总

| 指标 | 数量 |
|---|---|
| 开放 PR 合计 | 5 |
| R1 可合并外部收据 | 4 |
| R2 检查/规则阻塞 | 1 |
| R3 密钥登记类 | 0 |
| R4 检查/合并状态待完成 | 0 |
| R5 草稿 PR | 0 |
| R6 合并冲突 | 0 |
| R7 合并保护阻塞 | 0 |
| R8 分支落后 | 0 |
| 开放 issue 合计 | 1 |
| N1 锚点 issue | 1 |
| I1 待分诊 issue | 0 |
| D1 待登记候选 | 1 |
| D2 已替代草稿 | 1 |
| X1 已否决留档 | 1 |
| A0 已落行归档提案 | 3 |
| P0 其他提案文件 | 14 |
| BACKLOG 冻结项 | 7（已过触发日 6 / 外部触发 1） |
| OPEN-BOARD 引用漂移 | 4 / 4 |

## 1. 当前开放 PR（5 件）

| 类 | 条目 | 实测状态 | 阻塞/待办 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| R2 检查/规则阻塞 | math #83 `EXT-FC-0066 S1-only ARTIFACT_STATED + ROW-2026-0304 T0 method receipt` | open / MERGEABLE / UNSTABLE；gate=COMPLETED/FAILURE, lean-s2=COMPLETED/SKIPPED, method-gate=COMPLETED/FAILURE, pre-gate=COMPLETED/FAILURE, structure=COMPLETED/SUCCESS | 失败检查：gate: FAILURE；method-gate: FAILURE；pre-gate: FAILURE | 作者修复失败检查并重跑 CI；不属于 registrar 闭合 | 1 次作者改写 + 1 次 CI 复跑 |
| R1 可合并外部收据 | physics #26 `PHY-0057/measure: external clean-clone reproduction receipt (hong9great)` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | physics #27 `PHY-0059/measure: external clean-clone reproduction receipt (hong9great)` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | physics #28 `PHY-0056/measure - external clean-clone reproduction receipt` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | falsification #25 `FAL-0015: fill threshold_recompute_receipt slot (external)` | open / MERGEABLE / CLEAN；无 check | 等待 registrar 判词；不改行状态 | 判词 + 合并 | 1 次判词 + 1 次合并 |

## 2. 开放 issue（1 件）

| 类 | 条目 | 处理 | 代价 |
|---|---|---|---|
| N1 锚点 issue（Ledger effect: none） | math #5 `day-15 channel intervention: proposal P-0030 filed on Left to Solve (2026-12-12)` | 可选：保留为时间戳，或按锚点关闭 | 0 行状态影响 |

## 3. 提案与草稿（20 个文件）

| 类 | 文件 | 实测状态 | 说明 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| D2 已替代草稿 | `proposals/DRAFT-A1-prime-cap-set-f3-8.json` | DRAFT_FOR_REGISTRAR | 正式行已存在：ROW-2026-0398；命中行：ROW-2026-0398 | 标 retired / 移入归档（不改正式行） | 1 次文件归档处置 |
| D1 待登记候选 | `proposals/DRAFT-B1-prime-schur-s6.json` | DRAFT_FOR_REGISTRAR | 仍是 DRAFT，未写 rows/，无正式 row_id | 由 registrar 登记正式行后，才可进 program / 收据链路 | 1 次正式行登记；随后 checker 入 pre-gate |
| X1 已否决留档 | `proposals/REJECTED-D1-muon-g-2.json` | REJECTED_DRAFT | 不是债务 | 保留留档 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0130.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0131.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| A0 已落行归档提案 | `proposals/ROW-2026-0132.v2.json` | - | 正式行已存在；不是开放草稿 | 保留归档 / 不计债 | 0 次动作 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0002-D2.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0010-L2-excl-unbounded.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0015-L2-excl-rigidity.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0199-T1-reprove.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0200-T1-recompute.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0201-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0203-T1-classify.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0204-T1-flow.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0205-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0206-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0207-T1-prove.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0209-T1-search.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/formalization-ROW-2026-0212-T1-construct.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |
| P0 其他提案文件 | `proposals/split-ROW-2026-0209-T1-search.json` | - | 非 DRAFT/REJECTED，需人工核对 | 人工核对 | 1 次分诊 |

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

