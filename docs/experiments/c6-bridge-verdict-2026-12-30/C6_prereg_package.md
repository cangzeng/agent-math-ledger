# C6 预注册包（v2，fail-closed 执行器版）

执行前逐项填死，填完算 sha256 存档；事后任何改动即废。配套执行器：`bridge_C6_verdict.py`（stdlib-only）。
预注册模板中的占位符在正式执行前必须全部删除；执行器遇到 `<<`、`填：`、`YYYY-MM-DD`、`待填`、`TBD`、`TODO` 会直接拒绝运行。

## 预注册 JSON 模板

```json
{
  "schema": "c6-prereg/v2",
  "repo": "cangzeng/agent-math-ledger",
  "commit": "<填：钉死的 40 位 commit hash>",
  "as_of": "<填：观测截止日 YYYY-MM-DD>",
  "t0": "2026-11-28",
  "t1": "<填：账期终点 YYYY-MM-DD，t1 不得晚于 as_of>",
  "date_basis": "UTC",
  "registrar_logins": ["<填：登记官 GitHub 登录名，逐人展开，禁 team slug>"],
  "registrar_logins_evidence": "<填：登记官名单来源与文件哈希>",
  "h_roster": [],
  "h_roster_evidence": "<填：该 commit 的 branch protection required reviewers 与 CODEOWNERS 证据；无则写明为空并给证据>",
  "r_rate": "<填：加权代价率，正数，人日/日或元/日>",
  "tau_days": "<填：预算窗天数，正数，日>",
  "weight_unit": "<填：person-days 或 CNY>",
  "weight_note": "<填：r 与 tau 的预注册依据；禁止由 Δ 反推 r>",
  "channels": [
    {
      "id": "ch1",
      "content": "分叉加全量导出",
      "delta": "<填：ch1 被毁的加权重建代价，正数>",
      "humdep_declared": false,
      "evidence": "<填：公共仓库可 fork 的直接证据>"
    },
    {
      "id": "ch2",
      "content": "宪法回滚程序",
      "delta": "<填：ch2 被毁的加权重建代价，正数>",
      "humdep_declared": true,
      "evidence": "<填：GOV3 回滚由登记官账户执行的提交哈希与证据>"
    },
    {
      "id": "ch3",
      "content": "登记官自持钥匙离场重建",
      "delta": "<填：ch3 被毁的加权重建代价，正数>",
      "humdep_declared": true,
      "evidence": "<填：custody 声明在 leaderboard 或登记册的披露记录及哈希>"
    }
  ],
  "channel_loss_events": [
    {
      "date": "<填：YYYY-MM-DD，必须在 t0..t1 内>",
      "channel": "<填：chX，必须存在于 channels>",
      "delta_used": "<填：必须等于该 channel 的 delta>",
      "evidence": "<填：通道实际消失的证据哈希；无事件则整个数组为 []>"
    }
  ],
  "independent_offline_copy": {
    "verified": false,
    "status": "<填：VERIFIED 或 ASSUMED_NOT_VERIFIED>",
    "evidence": "<填：是否找到并校验了独立离线副本的证据；未验证时说明独立性只是条件假设>"
  }
}
```

## 修复后的字段口径

1. **`registrar_logins` 与 `h_roster` 分列。**
   - `registrar_logins` 是公式里的“登记官”集合，决定 `g` 与 `v_h` 的身份归属；只允许具体 GitHub 登录名，禁止 `org/team` 或 `@org/team`。
   - `h_roster` 只记录该 commit 上 branch protection 的 required reviewers 与 CODEOWNERS 中的具体账号；允许为空数组 `[]`（当两者皆为空时），但必须在 `h_roster_evidence` 写明证据；禁止 team slug。`h_roster` 不再被当作登记官集合使用。
2. **`v_h` 未合并关闭的“附判词”证据规则。**
   - 先分页拉完整 `/issues/{n}/timeline`；缺 `closed` 事件、缺 actor、分页或 API 异常一律非零退出，不吞异常、不 WARN 后继续。
   - 取与 `closed_at` 对齐的最后一个 `closed` 事件 actor 作为关闭者；关闭者不是 `registrar_logins` 成员则不计入 `v_h`。
   - 关闭者是登记官时，再分页拉 `/issues/{n}/comments`、`/pulls/{n}/reviews`、`/pulls/{n}/comments`；只有同一关闭者在 `[closed_at - 24h, closed_at + 1h]` 内留下非空 issue comment / review / review comment，才计为“关闭附判词”。所有关闭逐条写入结果文件的 `closed_unmerged_audit`，无判词的不计入。
3. **`merged_by` 空值处理。**
   - 列表端点 `/pulls?state=all` 的 `merged_by` 可能为 `null`；执行器对窗口内已合并 PR 并发拉取单 PR detail 端点取 `merged_by.login`。若 detail 仍为空，则抛出 `DataFetchError` 非零退出，不出现 `NoneType` 崩溃，也不猜测归因。
4. **预注册前置校验。**
   - 调用任何 API 前校验：占位符清零、日期格式与 `t0 ≤ t1 ≤ as_of`、`date_basis == UTC`、`commit` 40 位小写 hash、`registrar_logins` 非空、`h_roster` 登录名合法、`r_rate > 0`、`tau_days > 0`、通道 id 唯一、每条通道有正数 `delta`、失效事件通道引用合法且不重复、事件日期在账期内、`delta_used` 与通道 `delta` 一致、证据字段非空、`independent_offline_copy.verified` 为布尔且证据非空。
5. **独立性前提（v2 文本补丁）。**
   - ch1（平台灭失/转私有）与 ch2（history 被改写/治理文件被毁）只有在存在并验证了独立离线副本时才是失效模式不交；否则两条通道的失效模式可能由同一事件同时击穿。预注册必须在 `independent_offline_copy` 中如实记录 `verified` 与证据；若为 `false`，状态只能是 `ASSUMED_NOT_VERIFIED`，不得在判决书或预注册里把独立性写成已证事实。
6. **数值口径与执行。**
   - `kill` 比较使用十进制精确比较 `delta_used > r_rate * tau_days`；`delta_used` 不得手填一个与通道权重表不一致的值。
   - `--selftest` 覆盖四值判决树、timeline fail-closed、null `merged_by`、关闭判词规则、角色分列、分页；`--poison` 覆盖占位符、team slug、未知通道、窗口外日期、delta 不一致、重复失效、缺独立性声明、非正预算参数，以及 API fail-closed。

## 执行与归档

1. 离线自测与毒化自测：
   - `python bridge_C6_verdict.py --selftest`
   - `python bridge_C6_verdict.py --poison`
2. 冻结预注册：清掉模板占位符写为 `prereg.json`，计算 `sha256` 写入 `prereg.sha256`；此后不得修改。
3. 执行：
   - 设置 `GITHUB_TOKEN` 或 `GH_TOKEN` 后运行 `python bridge_C6_verdict.py --prereg prereg.json --out verdict_out/`。
4. 归档：
   - `prereg.json` 与 `prereg.sha256`
   - `verdict_out/C6_verdict_result.json`
   - 执行 stdout 日志（预注册执行时建议重定向到 `verdict_out_stdout.txt`）
   - 通道行使记录与 `closed_unmerged_audit`（已内嵌于结果 JSON）
5. 判决树输出四值之一：`SPECIMEN_NOT_IN_SCENARIO`（任一通道 `humdep_declared=false`，附发现记录）、`INCONCLUSIVE`（`N_pos=0`）、`L_DEAD`（判死日对归档 no-go）、`L_ALIVE`（全部合格日对通过）。`INCONCLUSIVE` 与 `SPECIMEN_NOT_IN_SCENARIO` 均为合法输出，不折成 `L_ALIVE`，不接受补救性解释。