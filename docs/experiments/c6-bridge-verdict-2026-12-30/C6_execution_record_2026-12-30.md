# C6 V2 预注册执行记录（2026-12-30）

## 1. 产物与哈希

工作目录：`D:\Doubao工作区\2026-12-30\C6-prereg\`

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `bridge_C6_verdict.py` | 37336 | `0e71f50365e1685088a404f16736e996556941213d42bc210db2448918416ba0` |
| `C6_prereg_package.md` | 6735 | `31f2d2224b12e37ba48dbab2b6fbc20b3744257eb90ec1e15e9f6aab1a529ac0` |
| `prereg.json` | 3596 | `90edc8a5332f512272726311c52a70df2b2efe04dda867c45a7426aba1f58f41` |
| `prereg.sha256` | 79 | `b2ca646a1e72038742fe2b0493f47c434937fa32e66bb92f8e4e195d8f739d4f` |
| `verdict_out/C6_verdict_result.json` | 24021 | `ccce3d68bd5af05327d58fbda970f96487a004882a85575208bd1fc31991e6e3` |
| `verdict_out_stdout.txt` | 249 | `3749521677ac88db12095bd40f101eb4a9b86166609105f69c4266f23b5551a8` |

注：`prereg.json` 的 SHA-256 已在结果文件的 `inputs_sha256` 中复核一致。

## 2. 执行器修复与自测

- `python -m py_compile bridge_C6_verdict.py`：通过。
- `python bridge_C6_verdict.py --selftest`：`SELFTEST OK (10/10)`。覆盖四值判决树、timeline API 失败 fail-closed、`merged_by=null` 非零退出、未合并关闭判词规则、`registrar_logins`/`h_roster` 分列、分页全量拉取。
- `python bridge_C6_verdict.py --poison`：`POISON OK (13/13)`。覆盖占位符、team slug、未知通道、账期外事件、`delta_used` 与通道 `delta` 不一致、重复失效登记、缺独立性声明、非正预算参数，以及 timeline/关闭事件/`merged_by` 缺失三类数据毒化。

主要行为变化：

1. 执行器不再把 `h_roster` 当登记官名单；新增 `registrar_logins`，`h_roster` 只作 H 节点元数据并校验 login 写法（禁 `org/team`）。
2. 未合并关闭 PR：timeline 分页全量读取，任何 API 异常或缺失 `closed` 事件即抛 `DataFetchError` 非零退出；登记官关闭还必须存在同一关闭者在 `[closed_at−24h, closed_at+1h]` 内的非空 issue comment / review / review comment 才计入 `v_h`，并写出逐条 `closed_unmerged_audit`。
3. 已合并 PR：列表端点的 `merged_by` 为 null 时并发拉取单 PR detail 端点；仍为空则非零退出，不再出现 `TypeError` 或静默漏计。
4. 预注册在任何网络调用前完整校验字段与引用；`channel_loss_events` 的 `delta_used` 必须等于通道权重表的 `delta`，日期必须在账期内，通道不得重复失效。
5. 结果 JSON 纳入预注册中的 `independent_offline_copy` 状态，不再把未验证的通道独立性当作默认已证。

## 3. 本次预注册参数（已冻结）

| 字段 | 值 |
|---|---|
| `repo` | `cangzeng/agent-math-ledger` |
| `commit` | `8b7754f13c5ba9e9387293093972c3e745fa5e54` |
| `as_of` | `2026-12-29` |
| `t0` / `t1` | `2026-11-28` / `2026-12-29` |
| `date_basis` | `UTC` |
| `registrar_logins` | `["cangzeng"]` |
| `h_roster` | `[]` |
| `r_rate` / `tau_days` | `0.25` 人日/日 / `14` 日（`r·τ = 3.5` 人日） |
| 通道 Δ 权重 | ch1 `1.0`；ch2 `2.0`；ch3 `1.0` 人日 |
| `channel_loss_events` | `[]` |
| `independent_offline_copy.verified` | `false`（`ASSUMED_NOT_VERIFIED`） |

参数依据：

- `commit` 为执行当日（2026-12-30 08:13 CST 左右）抓取的远端 `main` HEAD，对应 `2026-12-29T23:41:10Z` 的 `#247` 合并提交；满足模板“执行当日 HEAD”口径，同时覆盖 `t1 = 2026-12-29`（UTC 日界）的全部 PR 活动。
- 登记官名单来源：`data/registrar-constellation.json`（commit 内 SHA-256 `42bf9bc9…`）S-001 `cangzeng` 为 `registrar`；S-002 `hong9great` 为 `deputy_lane`（非第二登记官、无投票权）。
- H 名单来源：commit 内 `docs/DECISION-2026-12-29-COMPETE-CREDIT-PR-D.md`（SHA-256 `b254cd3a…`）写明 classic branch protection 的 `required_approving_review_count = 0`；该 commit 树中无 `CODEOWNERS` 文件，故 required reviewers 与 CODEOWNERS 的 H 名单为空。GitHub branch protection REST 读在本机 PAT 下返回 HTTP 403，记录中已注明是“规则文本 + 树扫描”证据，不冒充实时 API 读回。
- 权重为预注册假设参数（非实测估计）；`r` 与通道 Δ 独立设定；本次无通道失效事件，`kill` 不触发。
- 独立性：未定位并验证独立离线副本，`ch1`/`ch2` 失效模式不交仅记为 `ASSUMED_NOT_VERIFIED` 条件假设；未将其写成已证事实。

## 4. 执行结果

命令：`python bridge_C6_verdict.py --prereg prereg.json --out verdict_out/`（退出码 0）

```json
{
 "verdict": "SPECIMEN_NOT_IN_SCENARIO",
 "reason": "humdep 假：不经 H 的通道 ch1",
 "n_pos": 0,
 "result": "verdict_out\\C6_verdict_result.json",
 "inputs_sha256": "90edc8a5332f512272726311c52a70df2b2efe04dda867c45a7426aba1f58f41"
}
```

真实计数：

- 窗口内 PR 总数 221；其中已合并并关闭 192，未合并关闭 28，仍开放 1。
- `g` 合计 120（221 个 PR 作者中非登记官 `cangzeng` 的 PR 数：221 − 101 = 120）。
- `v_h` 合计 207：登记官 `cangzeng` 的 merge 188 次 + 登记官关闭且附判词 19 次；另有 4 次 merge 由 `github-actions[bot]` 执行，未计入登记官吞吐。
- 未合并关闭审计 28 条：关闭者为登记官且附判词 19 条；关闭者为登记官但无判词 2 条（#235、#3，未计入）；关闭者非登记官 2 条；bot 关闭 5 条。
- 逐日表 32 天（2026-11-28 至 2026-12-29，UTC 日界）；有活动日 15 天；`b` 全期为 3（无通道失效事件）。
- 合格日对 12 对；`rise` 5 对；由于 `ch1.humdep_declared=false`，`n_pos=0`，按判决树先判 `SPECIMEN_NOT_IN_SCENARIO`，不进入 L 的判死/判活分支。

## 5. 边界与发现

1. 本次合法输出是 `SPECIMEN_NOT_IN_SCENARIO`，不是 `L_ALIVE`，也不是 `L_DEAD`：公开仓库的 fork/导出通道不需要经过 H，标本没有进入桥句“全部出口都依赖 H”的场景。
2. 本次预注册将 `h_roster` 钉为空（branch protection 要求审批数为 0 且无 CODEOWNERS），这是分支保护/CODEOWNERS 形式定义的 H 名单；`ch2`/`ch3` 的 `humdep_declared=true` 是 v2 文本按登记官账户/自持钥匙所作的预注册声明。两者口径的差异应在后续 v2 文本修订中明确区分“H（branch protection/CODEOWNERS 节点）”与“登记官执行主体”，避免把登记官账户直接等同于 H 节点。
3. `independent_offline_copy.verified=false`：ch1 与 ch2 的失效模式不交目前是条件假设，不是已证结论；若未来补验独立离线副本，应另立新预注册并重新计算哈希，不改本次档案。
4. `r_rate=0.25`、`tau_days=14`、通道 Δ 值均为预注册假设参数；本次没有通道失效事件，判决不依赖 `kill` 分支；若未来要检验 `kill` 阈值，须在新的预注册中独立冻结权重与预算。