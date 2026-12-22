# DEEPMIND-S2-INTAKE — DeepMind Formal Conjectures S2 波次 0（100 条）

> 日期：2026-12-19。上游：`google-deepmind/formal-conjectures`。
> 本批共 100 条 S2 单（波次 0）：先落 50 条 `FC100SolvedSet2` 前缀，再补齐 50 条；不改写上游陈述，不导入 LEFTOSOLVE 题面。
> 全仓 1,973 / 1,952 的完整分级不在本批范围，未做的不报数。

## 1. 钉仓与许可

| 项 | 值 |
|---|---|
| 仓库 | `google-deepmind/formal-conjectures` |
| 钉死 commit | `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`（commit date 2026-12-19T04:24:33Z） |
| 抓取时间 | `2026-12-19T14:45:44+08:00` |
| 选货子集 | `FormalConjectures/Subsets/FC100SolvedSet2.lean` sha256 `c8ae7a398815674ce9f19d313986c1638cde64f0e1331e9f6af969a3d06b7900`；`FormalConjectures/Subsets/FC100SolvedSet1.lean` sha256 `52253b3481df1493b37ff74db10bd54e000b2eb8547f235328e2569de19f976f`；其余 8 条来自同一钉死 commit 的语料按路径排序回退 |
| 上游许可 | `LICENSE` 为 Apache License 2.0；上游 README 「Licensing」同时声明：所有软件 Apache-2.0，其他材料 CC-BY 4.0 |
| 归属 | The Formal Conjectures Authors, google-deepmind/formal-conjectures（逐卡写入 `origin.attribution`） |
| 目录声明 | `external-deepmind/LICENSE.md` + `external-deepmind/NOTICE.md` |

上游 README 对形式化准确性自述：无证明的形式化「inherently challenging... subtle inaccuracies
can arise」。因此忠实性车道不因来源是 DeepMind 而豁免（`docs/FC-PILOT-SELECTION.md` 的选货纪律同样适用）。

## 2. 选货读数（实测）

- `FC100SolvedSet2` 100 条：24 条当前带 `formal_proof` 属性，76 条为 `@[category research solved]` 且无 `formal_proof`；
  取其中 73 条（原 50 条前缀 + 其余 23 条），跳过 3 条重复/含糊项：
  - `Transcendental.transcendental_gamma_one_div_three`（源文件与 FC-PILOT `ROW-2026-0123` 同文件）；
  - `Green14.green_14_polynomial_k_eq_3`（源文件与 FC-PILOT `ROW-2026-0125` 同文件）；
  - `Erdos408.erdos_408.variants.ford_konyagin_luca`（docstring 指向「第三问未形式化」的上下文，忠实性含糊）。
- `FC100SolvedSet1` 100 条：26 条为 `research solved` 且无 `formal_proof` 且有 docstring；
  按同文件不重复、与已有 50 条和 FC-PILOT 不同文件、去重后取 19 条；19 条无 docstring 的一律跳过，不给 strict。
- 回退 8 条：在钉死 commit 的完整语料中按路径排序取前 8 个不同源文件，仍须 `category research solved`、无 `formal_proof`、有明确 docstring；
  回退候选声明池 1,355 条（未做文件去重前），只取 8 个不同源文件。
- 最终 100 条：每条一文件、一条声明，无重复文件、无重复声明，全部 `category research solved` 且 `formal_proof=false`。
- 忠实性对照材料覆盖率：Set2 100/100 有 docstring；Set1 81/100 有 docstring、19/100 无 docstring（无 docstring 分支整批跳过）；
  回退池只取有 docstring 的条目。**没有把注释覆盖低的分支硬标 strict**。

## 3. 卡片结构

- 卡号 `EXT-FC-0001` … `EXT-FC-0100`；主索引 `external-deepmind/cards.json`；
- 冻结摄入包 `external-deepmind/source-extract.json`（生成器输入，不是第二真源）；
- 每卡必填字段：
  - `origin`：source / source_id（声明全名）/ url（blob 锚 + 行号）/ retrieved_at /
    revision（commit sha）/ commit_sha / source_path / line_range / license / license_url / attribution；
  - `source_text_verbatim`：`lean_statement`（逐字签名，到 `:=` 前截断）、`docstring`（逐字）、
    `category_attr`、`source_path`、`line_range`；
  - `statement_en` = `lean_statement`，`statement_sha256` = sha256(`lean_statement`)；
  - `fidelity` ∈ {`strict`, `human-required`}，逐卡 `fidelity_note`；
- S1 上游已给：`stage_progress = S1-UPSTREAM`，`s2_only = true`，`order_stage = S2`；
  `work_orders.py` 只为这类卡生成 `E-external-S2` 工单（S1 不是订单）。S1 里程碑保留以供
  `feed_check` 与状态机识别（`ARTIFACT_STATED`），`effort_min = 0`、`upstream_satisfied = true`；
- 生成器：`python tools/build_external_deepmind.py .`；`--check` 逐字节比对派生件；
  `--poison` 跑 7 个毒化夹具。

## 4. 忠实性车道

- `strict`（73 张）：docstring 给出明确数学陈述，摄入时对照 Lean 签名；无改写；
- `human-required`（27 张）：docstring 缺失/依赖上下文/未复述目标或留下未定义对象；
  原 50 条中的 7 张为
  `EXT-FC-0011` `Bugeaud08.problem_10_8.variants.exceptional_set_dimH_zero`、
  `EXT-FC-0016` `Erdos507.erdos_507.variants.upper_cpz24`、
  `EXT-FC-0021` `Erdos723.erdos_723.variants.leq_11`、
  `EXT-FC-0041` `Green41.minCopies_set_nonempty`、
  `EXT-FC-0043` `Green4.large_green_4`、
  `EXT-FC-0048` `Arxiv.«2606.03696».bondy_conjecture.variants.large_explicit`、
  `EXT-FC-0049` `Green2.green_2_lower_bound_sanders`；
  新增 50 条中 20 张按同一标准标 `human-required`，不硬标 strict。

## 5. 生成物与派生纪律

`build_external_deepmind.py` 从 `source-extract.json` 生成 204 个文件：
`cards.json`、`INDEX.md`、`LICENSE.md`、`NOTICE.md`、`cards/EXT-FC-*.json`（100）、
`pages/EXT-FC-*.md`（100）。CI 步骤运行 `--check`（任何手改派生件即红）与 `--poison`
（7 个毒化夹具必须全部被拒：改哈希、未钉 commit、开放题冒充 S2、已有 `formal_proof`
的陈述冒充 S2、strict 但无 docstring、重复声明、卡数漂移）。

## 6. 接线读数（实测）

- `tasks.json`：cards=343，其中 `external_cards=151`（OEIS 51 + DeepMind 100），
  `external_deepmind_cards=100`，`external_illformed=0`；
- `WORK-ORDERS.md` / `data/work-orders.json`：orders=295（含 37 张 `R-runnable`、
  8 张 `A-provenance`、45 张 `B-artifact`、51 张 `E-external-S1`、151 张 `E-external-S2` 等）；
- `feed_check.py`：`EXTERNAL cards=151 children=1 stated=100 closed=0`，`PROBLEMS 0`（重生成后实测）；
- `check_external_pages.py`：`pages checked 51, problems 0`（OEIS 子目录）；
- `lean_stage_check.py`：`load_card` 同时检索 `external/cards.json` 与
  `external-deepmind/cards.json`。

## 7. 红线自查

| 红线 | 本批状态 |
|---|---|
| 不批量导入 LEFTOSOLVE 题面（CC BY-SA） | 遵守：本批只读 DeepMind 仓库，未接触 LEFTOSOLVE 库存 |
| 不把开放题标 admissible 冲数 | 遵守：100 张全部 `category research solved` 且 `formal_proof=false`；`closure_admissible=false` |
| 忠实性不过的卡停在 weak | 遵守：27 张 `fidelity: human-required` 不标 strict |
| 不镜像源仓 | 遵守：只保存 100 条逐字陈述/docstring 摘录 + 锚点，不复制仓库文件树 |
| S1/S2 不可合并 | 遵守：S1 上游已给不是订单，工单只发 S2；S1-only 提交仍判 `ARTIFACT_STATED`，可按零 credit 收据落卷，只有 S2 `CLOSED` 才闭合卡 |

*复核人：待外部审查*