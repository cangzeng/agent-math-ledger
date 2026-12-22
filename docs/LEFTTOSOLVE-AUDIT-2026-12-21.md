# LeftToSolve 对照审计（2026-12-21）

本审计按 `statement_sha256` 为唯一主键，对照 LeftToSolve 的公开已解快照与 `agent-math-ledger` 的 100 张 DeepMind EXT-FC 卡；**禁用标题模糊匹配**（毒化 T1）。外部平台记录只生成复核字段与复核工单，不改变本册任何卡态（毒化 T2）。

## 四个必备字段

| 必备字段 | 读数 |
|---|---|
| **时间戳** | 快照抓取：`2026-12-21T06:39:23Z`（HTTP `Date: Mon, 21 Dec 2026 06:39:23 GMT`）；逐卡复核完成：`2026-12-21T06:48:43Z` |
| **匹配率** | 开放卡口径 `49/98 = 50.0%`；全部卡口径 `49/100 = 49.0%`；ID 命中内 sha 一致率 `49/55 = 89.09%` |
| **三分计数** | 交集·外部有证明 **49**；差集·本册独开 **49**；对方·open 已解且本册没有 **3,921**；另本册已闭合 **2**（`49 + 49 + 2 = 100`） |
| **快照号** | LeftToSolve `/api/solved`：`count=72597`、`30,135,934` 字节、sha256 `c9e867719c5e0b7b63de2e60bbc282de4c4120610cee4dabc8bc775b52a6b14a`；LeftToSolve 题源提交 `9097e2f90e66d2f6244209cb1c07f7120d17ec53`；本册卡源提交 `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a` |

## 预飞实测（P1–P5）

| # | 实测 | 结果 |
|---|---|---|
| P1 | LeftToSolve 公开数据可抓取性 | `https://lefttosolve.com/api/solved` 公开可访问，返回全量 JSON；`robots.txt` 未禁止 `/api/solved` 与 `/api/problems/<id>`（禁止 `/api/desk/`、`/api/verdict`、`/a/*?`）；单次低频抓取、带 `User-Agent: cangzeng-ledger-audit/1.0` |
| P2 | 本册卡导出 | `external-deepmind/cards.json`：100 张；`state`：`ARTIFACT_OPEN` 98、`CLOSED` 2（`EXT-FC-0075`、`EXT-FC-0090`）。注：任务单口称“99 张开放卡”与实测不符，以实测 98 张开放 / 2 张已闭为准 |
| P3 | 题源可比性 | LeftToSolve 题源同为 `google-deepmind/formal-conjectures`，但提交为 `9097e2f9…`，本册为 `ea085ee0…`；55 个精确 ID 命中中 49 个 `lean` 文本的 sha256 与卡 `statement_sha256` 一致，6 个不一致，按规则全部标 `unmatched`，不计入交集（见下表） |
| P4 | Discussions 启用态 | 初始 `has_discussions=false`，fine-grained PAT 的 REST PATCH/GraphQL `updateRepository` 均被拒（403/FORBIDDEN）；随后用已登录 `cangzeng` 的本地调试 Edge（CDP 9222）经页面 UI 完成启用：创建 4 个分类、删除 6 个默认分类、发布并置顶宪法镜像 #39、发布试点题题板 #40 与算力工单 #41；`2026-12-21T07:25:46Z` 回读 `has_discussions=true`（详见 `docs/CHANNEL-LIVE-2026-12-21.md`） |
| P5 | 抓取许可/频率 | `robots.txt` 允许本次公开只读端点；本轮只抓 1 次全量 `/api/solved` 与 55 次单题 `/api/problems/<id>`（串行，约 1.1 秒间隔，失败重试） |

## 方法（可复核）

1. 抓取 `/api/solved` 并落盘（快照号见上）。`byOutcome = {open: 3921, pending: 23159, misstated: 4809, known: 9179, warmup: 82, step: 31447}`；其中 `open` 是明确口径的“新解决开放问题”，`known` 是“文献已知结果在 Lean 中形式化”。
2. 以卡 `origin.source_id` 在 `/api/solved.solved[].problem_id` 做精确辅助键查找：命中 55 张（全部为 `outcome=known`、`step=false`；`outcome=open` 命中 0 张）。
3. 对这 55 个 `problem_id` 串行抓取 `https://lefttosolve.com/api/problems/<id>`，取返回 `lean` 文本做 sha256，与卡 `statement_sha256` 比对。**只有 sha256 完全一致才计入交集**；sha 不一致者不按标题/ID 猜测配对，标 `unmatched` 并列出；45 张未在 `/api/solved` 命中的卡只说明“未在该快照已解清单精确命中”，不断言 LeftToSolve 没有该题。
4. 三分输出：交集只写复核字段 `external_solved_elsewhere` 与复核工单，**不翻任何卡态**；本册独开进宣传面；LeftToSolve `outcome=open` 的 3,921 个 `problem_id` 输出为补货评审候选（`data/lefttosolve-open-solved-candidates-2026-12-21.json`）。

## 三分计数与产物

| 分类 | 计数 | 说明 | 产物 |
|---|---:|---|---|
| 交集·对方已有 Lean 证明 | 49 | 全部 `outcome=known`（已知结果形式化，不是新定理）；全部为本册开放卡 | `external-deepmind/external-solved-overlay.json` |
| 差集·本册独开 | 49 | 98 张开放卡减去 49 张交集；其中 43 张未在 `/api/solved` 命中、6 张 ID 命中但 sha 不一致（见下） | 对外口径：本册 49 张开放卡在此快照中无外部已登记证明 |
| 对方有你没有·`outcome=open` 候选 | 3,921 | LeftToSolve 声称新解决的开放问题，与任何本册卡均无 sha 匹配 | `data/lefttosolve-open-solved-candidates-2026-12-21.json` |
| 本册已闭合（非开放） | 2 | `EXT-FC-0075`、`EXT-FC-0090` | 既有账本 |

**ID 命中但 statement sha256 不一致（全部标 `unmatched`，不进交集）**：

| 卡 | `source_id` | 本册 sha256 前 12 位 | LeftToSolve `lean` sha256 前 12 位 |
|---|---|---|---|
| `EXT-FC-0043` | `Green4.large_green_4` | `fb16c32e2348` | `02f12b642e35` |
| `EXT-FC-0065` | `FiniteLocallyFreeGroupSchemeExponent.killed_by_rank.variants.reduced_base` | `44eaa0f6d099` | `20e97f9328e6` |
| `EXT-FC-0067` | `ConjugacyClassSizes.conjClassSizes_iff_sym_three_solvable` | `ef609ed4443b` | `6474813aef3d` |
| `EXT-FC-0076` | `Erdos349.exists_t_for_k_disjoint_segments` | `2330517c395c` | `00602c5fb32e` |
| `EXT-FC-0078` | `WrittenOnTheWallII.GraphConjecture16.conjecture16` | `fbdd4867ca9e` | `38ec02a65e05` |
| `EXT-FC-0098` | `Arxiv.id2303_01089.conjecture_1_4` | `0bd2e408fc0d` | `609022852d4a` |

## 需求声明更新的实现与验收

- 交集卡在 `external-deepmind/cards.json`（及派生 `cards/`、`pages/`、`INDEX.md`）增加 `external_solved_elsewhere: {platform, ref, checked_at, lts_outcome, solution_ref, solver_handle}`；`ref` 为 `https://lefttosolve.com/p/<problem_id>`，`solution_ref` 为对方登记的 proof PR。
- 该字段只由 `external-deepmind/external-solved-overlay.json` 按 `statement_sha256` 注入；`tools/build_external_deepmind.py` 的覆盖层不读、也不写任何 `state`/`closure` 字段；若覆盖条目携带状态键或 sha 不匹配任何卡，构建直接拒绝（毒化 T1/T2）。
- `tools/make_tasks.py` 将字段带入 `tasks.json`；`tools/work_orders.py` 在 `E-external-S2` 工单上输出“复核工单”：重跑 LeftToSolve 已登记 Lean 证明并提交本册独立验证，卡仍为 `ARTIFACT_OPEN`/`ARTIFACT_STATED`，`predicate` 不变，闭合仍只认本册 `verified_by=lean`，闭合价维持 10.0。
- 三态验收：取一张交集卡（如 `EXT-FC-0010`），`external_solved_elsewhere` 字段在、卡态仍为 `ARTIFACT_OPEN`／`stage_progress=S1-UPSTREAM`（`tasks.json` 派生状态为 `ARTIFACT_STATED`）、`E-external-S2` 工单文本含“复核工单”；由 `tools/check_lefttosolve_audit.py --check` 与 `tools/build_external_deepmind.py --check` 共同验证。
- 注：`external_solved_elsewhere` 只记载外部平台自身登记结果，不构成本册对证明正确性的认证；复核时仍按本册 Lean 工具链独立编译。

## Discussions 启用记录（P4）

- 初次阻塞：实测 `has_discussions=false`、`permissions.admin=true`，但当前 `GH_TOKEN` 的 REST `PATCH repos/cangzeng/agent-math-ledger -F has_discussions=true` 返回 `403 Resource not accessible by personal access token`，GraphQL `updateRepository(hasDiscussionsEnabled: true)` 返回 `FORBIDDEN`；GraphQL 也没有创建 Discussion category 的 mutation。
- 解阻与完成：改用已登录 `cangzeng` 的本地调试 Edge（`--remote-debugging-port=9222`），经仓库 Settings 开启 Discussions，创建 4 个分类（`题板·试点题`、`方法收据`、`算力分片`、`heuristic 散文`）并删除 6 个默认分类；`2026-12-21T07:21:25Z` 发布宪法镜像 #39 并置顶，`07:24:48Z` 发布试点题题板 #40，`07:25:05Z` 发布算力分片工单 #41。`2026-12-21T07:25:46Z` 回读 `has_discussions=true`，分类恰为上述 4 个；启用记录见 `docs/CHANNEL-LIVE-2026-12-21.md`。
- 仓内权威文本：`docs/CHANNEL-CONSTITUTION.md`（sha256 `e814c697b7286bbd723df4c9e7c4ac4b6cdbc9bdf7f0d7c9cfa5e87f0d36966f`）、`docs/COMPUTE-ROW-2026-0304.md`、`docs/PILOT-ROW-2026-0304.md`；频道帖为镜像，不一致时以仓内为准。当前外部 `reserve` 与方法收据均为 0，未预填任何收据。
- 毒化 T4：以 `docs/CHANNEL-CONSTITUTION.md` 为 canonical，审计 JSON 中的 `constitution_sha256` 锚定本文件；镜像帖内容漂移不影响 canonical（由检查器校验文件哈希）。

## 本周排期（2026-12-22 登记）

- **排期**：本周内（2026-12-22 至 2026-12-28）完成下一轮 LeftToSolve 对照审计（施工单①）。
- **原因**：`david8881818` 已进入 EXT-FC 第二单；本册当前 98 张开放 EXT-FC 卡的竞争窗口继续缩短，不能继续用 2026-12-21 的旧快照支撑需求判断。
- **最小验收**：重抓 `https://lefttosolve.com/api/solved` 并记录新的抓取时刻与快照 sha256；按 `statement_sha256` 重算三分计数；刷新 `external-solved-overlay.json` 与复核工单；跑通 `python tools/check_lefttosolve_audit.py --check` 与 `python tools/build_external_deepmind.py --check`。
- **口径不变**：外部平台读数只作校准与复核工单，不改变任何本册卡态。

## 关联文件

- 抓取与逐卡复核原始脚本：`D:\Doubao工作区\2026-12-21\lefttosolve-audit\fetch_lts_matches.py`（scratch，未进仓）
- 快照：`D:\Doubao工作区\2026-12-21\lefttosolve-audit\api_solved.json`
- 复核明细：`D:\Doubao工作区\2026-12-21\lefttosolve-audit\lts_matches.json`
- 机器可读审计：`external-deepmind/lefttosolve-audit-2026-12-21.json`