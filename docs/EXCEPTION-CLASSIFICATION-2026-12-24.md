# 例外集分类与治理债台账（2026-12-24 16:00 +08:00）

> 历史快照：本页是 2026-12-24 16:00 的手写桌面报告件，保留为当时读数。当前派生读数见 [EXCEPTION-SNAPSHOT.md](EXCEPTION-SNAPSHOT.md)（由 `tools/exception_snapshot.py` 从 pinned 输入生成，请勿手改）。
>
> 桌面报告件（实测快照），不是门禁，不改变任何行状态、credit、demand、reservation 或定价。
>
> 快照基准：`cangzeng/agent-math-ledger` `main` 本地 HEAD `74bc119`；三册通过 `gh pr list --state open`、`gh issue list --state open`、`proposals/`、`docs/BACKLOG.md` 实读。旧评审文本中的“12 个 open PR”与本次实测不符：当前三册合计 **open PR = 4**；其差额来自已合并的历史队列项（见 §4），本页不沿用旧计数。

## 1. 当前开放 PR（4 件）

| 类 | 条目 | 实测状态 | 阻塞/待办 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| R1 可合并外部收据 | physics #26 `PHY-0057/measure: external clean-clone reproduction receipt` | open / CLEAN / MERGEABLE；无 check | 收据文档只陈述 clean-clone 复现，不改行状态；等待 registrar 判词 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | physics #27 `PHY-0059/measure: external clean-clone reproduction receipt` | open / CLEAN / MERGEABLE；无 check | 同上 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R1 可合并外部收据 | falsification #24 `FAL: ASIN-HHC channel day-2 follow-up receipt` | open / CLEAN / MERGEABLE；无 check | day-2 audit 文档，明确不改 FAL-0024/FAL-0025 状态；等待 registrar 判词 | 判词 + 合并 | 1 次判词 + 1 次合并 |
| R2 schema 阻塞 | math #75 `ROW-2026-0304: S03 1e9-step megacheckpoint method receipt` | open / MERGEABLE / UNSTABLE；`method-gate` FAILURE，`pre-gate`/`structure` SUCCESS，`lean-s2` SKIPPED | `METHOD.md` 仍为 `aml-method-receipt/v1`，新收据须 v2；缺内嵌 `checkpoint`、`coverage_estimate` 与相应 judge 字段；`closure_allowed=false`，不是行闭合 | 作者改 v2 + 重生成 judge + CI 重跑；当前 registrar 无可合并动作 | 1 次作者改写 + 1 次 CI 复跑；不属于 registrar 闭合 |

R1 共 3 件、R2 共 1 件；**密钥登记类**当前 open PR 数为 0。三件 R1 若均按判词合并，仅完成外部收据归档，不产生任何行闭合或 demand 变化。

## 2. 未登记候选与草稿（2 个文件）

| 类 | 文件 | 实测状态 | 说明 | 关闭动作 | 关闭代价 |
|---|---|---|---|---|---|
| D1 待登记候选 | `proposals/DRAFT-B1-prime-schur-s6.json` | 仍是 DRAFT，未写 `rows/`，无正式 row_id | Schur S(6) 目标 538；checker 自测已过，但尚无正式行与 PC2 可引用目标 | 由 registrar 登记正式行后，才可进 program / 收据链路 | 1 次正式行登记；随后 checker 入 pre-gate |
| D2 已替代草稿 | `proposals/DRAFT-A1-prime-cap-set-f3-8.json` | 仍留在 `proposals/`，但正式行 `rows/ROW-2026-0398.json` 已存在 | A1′ 已成为 `ROW-2026-0398`；该草稿是取代后的旧件，不是 open candidate | 标 retired / 移入归档（不改正式行） | 1 次文件归档处置 |

`proposals/REJECTED-D1-muon-g-2.json` 为已否决留档，不是债务。

## 3. 锚点、状态漂移与冻结包（不计入开放 PR）

| 类 | 条目 | 实测 | 处理 |
|---|---|---|---|
| N1 锚点 issues | math #5 `day-15 channel intervention ... P-0030` | OPEN；正文明确 `Ledger effect: none` | 可选：保留为时间戳，或按锚点关闭；0 行状态影响 |
| M1 快照漂移 | `docs/OPEN-BOARD-2026-12-24.md` §3 | 该节称“当前有四个开放 PR”：math #55/#63/#64、fals #17；实测这四个 PR 均已在 2026-12-24 04:27–04:40 UTC 合并 | 不改写旧快照；如需，另加一行 dated addendum；本表取代其“当前队列”读数 |
| P1 冻结 backlog | `docs/BACKLOG.md` B-1..B-7 | 7 条冻结；B-2..B-7 的触发日 2026-12-12 已过，B-1 为外部触发 | 解除冻结须另行决定；本轮不自动开工，不计入当前 open PR 债 |

## 4. 历史队列核对

上一份 OPEN BOARD 列出的四个等待 PR 均已合并：

- math #55 `ROW-2026-0222 ...`：MERGED 2026-12-24T04:27:59Z
- math #63 `Python 3.9 compatibility ...`：MERGED 2026-12-24T04:40:18Z
- math #64 `QGB-02-proof.md ...`：MERGED 2026-12-24T04:40:18Z
- falsification #17 `rows/FAL-0027.json`：MERGED 2026-12-24T04:29:55Z

## 5. 汇总与建议队列

- **开放 PR 债**：4 件 = R1 三件 + R2 一件。
- **未登记/草稿**：D1 一件活跃 + D2 一件已替代。
- **锚点/漂移/冻结包**：N1 一件、M1 一件、P1 七件（其中六件已过触发日，仍冻结）。
- **建议关闭顺序**：先处理三件 R1 收据 PR（每个 1 次判词 + 1 次合并），再处理 math #75 的 v2 改写（作者动作），最后决定 B1′ 是否登记；D2 只做归档，M1 留 date note。
- **P-2 二维化暂缓（D 项）**：当前 `data/leaderboard.json` 的 `rows` 是 actor 聚合层，没有 program/row/shard 级 `coverage_shape` 字段；`programs_check` 的 PC5 只验 active key，不计算仲裁人排名。先把 P-2 写成“密度 + 覆盖形状”会产生一条无法机检的散文规则，故本轮不修改 `RULEBOOK-AMENDMENT-PROGRAM`；前置是先在 leaderboard 中落 per-row/per-shard footprint 与可计算 shape 指标，再开 amendment。
- **未纳入**：阈值合成种群仿真（RATIO_BOUND / coverage 1e9 / kill_if 窗口）按评审建议排入下一周期，不作为本轮施工件。