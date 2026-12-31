# 战争游戏计划（War-Game Program）

Status: **ACTIVE — Phase 0 skeleton, 2026-12-31.**

本文件规定合成对抗演练的边界与执行契约，不是数学证明，也不为真实经济利益下的行为参数背书。Phase 0 只落政策、候选登记骨架与编排器；所有 12 条候选保持 `PENDING`，对账晋级与实跑在后续阶段完成。

## 1. 总原则

1. **测机器，不测经济。** 合成对抗只验证登记处的检测机器是否按预期报错；真实 stake 下同 operator 串谋、场外暗盘形成、治理俘获、月 key 上限真实承压值等参数保持 `UNMEASURED`，清单落在 `data/war-games.json` 的 `unmeasurable_economics` 字段，不写进散文冒充已测。战争游戏的绿色结果不得为这些参数背书。
2. **沙盒实跑，主账本零污染。** 编排器在临时副本里跑基线、注入变异并复跑；不改主账本、不改历史行、不碰真实收件流。
3. **自跑零分。** 战争游戏是测试，不是贡献。登记官自跑只落运行记录，不铸感谢分、证明分或勤务分。
4. **毒饵另案。** 毒饵不入真实 intake 流，不预支费率，不到期自动开 DEBT。将来若启动，须另走修正案并挂接既有 `planted_defect` 显式标注与 display-only 纪律；未测到的捕获只能记 `UNMEASURED`。

## 2. 诚实边界

- `unmeasurable_economics` 中每项状态固定为 `UNMEASURED`；战争游戏报告不得将其改写为已测或已证。
- 状态指标只准叫 **预注册剧本通过率（n/n）**；不得叫“检出率”，不得据此外推未知攻击的检出率或整体安全性。
- 预注册剧本通过只说明：在指定基线、指定变异与指定预期失败层下，编排器判定契约成立。

## 3. 工件与治理边界

| 工件 | 角色 | 是否在 `GOVERNANCE_PATHS` |
|---|---|---|
| `docs/WAR-GAME-PROGRAM.md` | 政策文档，定义原则、边界与执行契约 | 是 |
| `tools/wargame_check.py` | 纯编排器，定义判定与执行契约 | 是 |
| `data/war-games.json` | 候选登记与对账数据（`war-games/v1`） | 否；改剧本数据不等于改规则 |

政策或编排器变更须走治理三件套（修正案 receipt、全量 affected-rows manifest、回滚补丁），只前向生效、不追溯历史行。`data/war-games.json` 的候选数据变更不触发治理门，但须通过 `wargame_check.py --check` 形状校验。

## 4. 候选对账与晋级

每条候选固定包含 `id` 与六个业务字段：`threat`、`baseline`、`mutation`、`expected_failure`、`dedup_status`、`source_anchor`。

`dedup_status` 四态：

- `PENDING`：尚未与现有单元负例对账；不得执行。Phase 0 的 12 条候选全部由此起步。
- `DUPLICATE_EXISTING`：已有负例覆盖，淘汰为剧本但保留一行记录。
- `PROMOTED`：对账后晋级，允许编排器执行；必须补全基线命令、变异脚本与预期失败层。
- `REJECTED`：经判断不构成有效演练，保留记录并停止推进。

晋级条件三条同时满足：**基线通过／变异后失败／失败命中预期层**。预期失败断言由 `expected_failure.layer`、`exit_code`、`marker` 三者组成；只变红但报错层或标记不匹配不通过。

## 5. 编排器契约

- `baseline.command` 为非空 argv 列表，在临时副本根目录执行；参数中的 `{root}` 替换为临时副本绝对路径；`expect_exit` 必须为 `0`。
- `mutation.script` 为仓库内相对路径的 Python 脚本；编排器以 `python <script> --root <副本路径>` 调用，退出码必须为 `0` 表示变异已注入；非零或超时记为 `MUTATION_ERROR`。
- 注入后重新运行同一条 `baseline.command`，退出码必须等于 `expected_failure.exit_code`（非零）且 stdout/stderr 含 `marker`。
- 结果状态：`DETECTED`（契约成立）、`UNDETECTED`（变异后仍通过）、`WRONG_FAILURE_LAYER`（退出码或标记不符）、`BASELINE_FAILED`、`MUTATION_ERROR`、`TIMEOUT`。
- `wargame_check.py --selftest` 只证明编排器能判对错，不包含、不冒充任何检测器自身的自测；检测器自测仍由既有门禁负责。

## 6. 阶段范围

- **Phase 0（本次）：** 政策文本、`data/war-games.json` 的 12 条 `PENDING` 骨架、编排器及自测、治理接入。
- **Phase 1a（后续）：** 候选与既有 102 次自测/毒例逐条对账，填写 `dedup_status`。
- **Phase 1b（后续）：** 仅对 `PROMOTED` 候选实跑，记录预注册剧本通过率（n/n）。
- **Phase 2（另案）：** 毒饵；不在本轮上线。
