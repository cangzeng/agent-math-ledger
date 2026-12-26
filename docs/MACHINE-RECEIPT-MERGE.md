# 机器收单权与收据自动登记

本文件记录收据级自动合并的授权边界。文本先落库，机器实现随后生效；实现不得越过本文件授权。

## 机器收单权

凡改动严格限于 `submissions/<ROW-2026-####|EXT-FC-####>/method-*/*` 路径、且形式门与机器门复跑全绿的 PR，由机器人自动合并，登记官不复核。自动合并只接收该 PR 新增的 `method-*` 目录（全部文件为新增）；对已合并收据目录的修改转人审。

以下永远属人审，自动合并器必须拒绝或转 `human-queue`：

- 任何触及 `rows/`、`data/`、`tools/`、`cards` 或其它派生视图的单；
- `CLOSED` 级单（含任何 `submissions/EXT-FC-*/Proof.lean` 或 S2 收口路径）；
- 任何未见过的新路径模式（新形制首例）；
- 宪法与文档单；
- 路径删除、重命名、符号链接、子模块、可执行位文件；
- PR 期间 head SHA 漂移，或同一 head SHA 的必需检查未全部完成；
- 白名单外文件、提交 `judge.json` 的 canonical 字段与复跑结果不一致、命令超时或 runner 异常。

## 三门与凭据隔离

1. **形式门**：`check_submission.py --root .` 在无凭据 runner 运行；只读检查，不接触 secret。
2. **机器门**：`method_gate.py --run` 在无凭据 runner 复跑；`shell=True` 只允许在无凭据作业中执行 PR 代码。
3. **合并/登记门**：特权合并器由 `workflow_run` 触发，不 checkout、不执行任何 PR 代码，只经 API 读取无凭据作业的结论并复验路径/tree/检查状态后调用合并接口。

机器门只对触及 `submissions/*/method-*/**` 的 PR 运行；普通 S1/S2 单不进入自动合并队列，由既有 Lean/人审通道处理。

`judge.json` 比对使用显式 canonical 字段集：`schema, state, verified_by, closure_allowed, task_id, method_id, pinned_command, pinned_environment, exit_code, stdout_sha256, stdout_raw_sha256, stdout_canon_sha256, canon_id, canon_code_sha256, stdout_match_class, scope, note, receipt_class, checkpoint, coverage_estimate, checkpoint_pricing, method_delta`。`judged_at` 是运行时间，不参与比对。新提交必须为 `aml-method-receipt/v3`（带 §D 四字段；v1/v2 只读兼容）；`checkpoint`/`method_delta` 的 extra canonical 字段由 `tools/method_gate.py` 生成并由 `method_gate_ci.py` 复跑比对；checkpoint 定价 CP-1..CP-5 见 `docs/RULEBOOK-AMENDMENT-COMPUTE-PRICING-2026-12-24.md`。

**长跑豁免**：钉死命令复跑预计超过 30 分钟的收据单退出自动队列；机器门 job 设 30 分钟硬超时，命令级超时为 1500 秒，超时转 `human-queue`，不使用步数估算。

## 自动登记与幂等

自动合并使用 `secrets.CHUBOT_TOKEN`（仅此仓的细粒度 PAT，至少含 `contents: write`、`pull requests: write`、`issues: write`；公开仓库读 check-runs 不额外依赖 `checks: read`，若页面提供 `Commit statuses`/`Checks` 只读项可顺手勾选；缺席时工作流直接报错、不合并），其 push 事件可触发 `record-method-receipts.yml`。合并调用走 GraphQL `mergePullRequest`（`expectedHeadOid` 锁死 head SHA）：REST `PUT /repos/{repo}/pulls/{n}/merge` 对来自 fork 的 PR 用细粒度 PAT 或 `GITHUB_TOKEN` 会返回 403（即使 `contents=write` 已生效），GraphQL 同一 token 可正常合并。若分支保护要求绕过，该 token 还需在 ruleset/branch protection 的 bypass 名单内。登记器在 push-to-main 之后只读扫描 `submissions/*/method-*`，从已合并的 `origin.json` 与 `judge.json` 生成 `data/external-receipts.json` 的 `method_receipt` 条目，再重建 `data/leaderboard.json` 与 `index.html` 并由 bot 身份提交。已存在的 `ref` 跳过，不重复记账；登记器只写 `data/` 与 `index.html`，不匹配 `submissions/**` 路径过滤，不自触发。

## 信任校准期

施工二上线后的头 14 天，登记官 nightly 抽查自动合并提交的 diff（复跑三门并核对收据条目）；发现一例错放即停用 `auto-merge-receipts.yml` 的回滚开关，先修门再恢复自动收单。