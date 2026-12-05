# UNATTENDED-PIPELINE-DESIGN.md — 无人值守流水线设计稿（只设计，不施工）

> 2026-12-05 第 5 件。用户定性：「终局图：轮询→PR 闸→push 闸→自动重建；实现项进 BACKLOG，
> 设计稿 12-12 后随 v0.4 评估。」本文件是**设计稿**，不是开工单；任何 gate 都未接线，
> 任何 workflow 都未启用。触发日 2026-12-12，与 B-3 的 `row_gate` 上云同一窗口。

## 0. 终局图（四段，每段一个失败出口）

```
  [轮询 watchdog]
       │ 发现外部事件（新反驳/新 PR/新预印本）
       ▼
  [PR 闸 row_gate]  ──拒──> 公开拒回收据（附 checker 原始输出），不进 main
       │ 通过
       ▼
  [push 闸 register-gate] ──拒──> main 不移动；Pages 不刷新
       │ 通过
       ▼
  [自动重建 scoreboard] ──拒──> 不写 index.html（REFUSED: no page written）
       │ 通过
       ▼
  Pages 发布一次读数（derived-only）
```

四段的**共同不变量**：任何一段的通过都不能改写行文件内容之外的事实；checker 是判断的
唯一来源；拒收是公开收据而非静默丢弃；每段都钉死输入 commit 与环境。

## 1. 轮询 watchdog（已有形态，未装）

- 形态：定时 automation，调用外部场地探针（12-09 LeftToSolve 四探针为首个真实用例）；
  输出事件候选，不直接改行。
- 失败出口：探针读到矛盾读数 → 记 C6 零动作观察事件，不自动开矿、不发帖。
- 与 C6 的边界：轮询只做**观察与排队**；「去别人家喊」的沉默协议不变。

## 2. PR 闸 `row_gate`（骨架已在 `D:\AGI\guardrails\row_gate_20261130\`，不可原样装）

按 B-3 已坐实的四条缺陷逐条补齐后才可上云：

| 缺陷 | 设计处置 |
|---|---|
| 幻影 schema | 改成读真实六字段（`row_id` / `object_registration` / `proposition_registration` / `certificate_status` / `protocol_slots` / `history`） |
| R5 自报 actor 可绕过 | 绑 PR author + commit SHA；按 UTC 日对**已有行**计数，不自报 |
| workflow 跑 PR 自带 gate | gate 从 base 分支钉死取，不从 PR checkout 取 |
| R1 多文件判断错误 | 逐文件判，去掉 `next(... or True)` |

## 3. push 闸 `register-gate`（现存 `.github/workflows/register-gate.yml` 需对齐 v0.3）

现状：workflow 跑 `check_register.py`，rulebook gate 指向 `RULEBOOK-v0.1.md`。设计的终局是
`check_register_v03.py rows --rulebook-tag v0.3-rulebook@<40hex>`，且：

- tag 必须是真 40-hex，DRAFT/FROZEN-probe 不得过闸（FIX a 已经把这条做成真门）；
- beacon 自检保留 `CLOSURE CONDITION: SATISFIED`；
- 与 PR 闸不重叠：PR 闸查准入（洪水/假 VERIFIED），push 闸查全册一致性。

## 4. 自动重建 scoreboard（复用现有脚本，不新写评分器）

命令固定为
`python scoreboard/build_scoreboard.py --rulebook-tag v0.3-rulebook@<40hex> --commit <head>`。
重建前必须过 `verify_scoreboard.py` 七项与 `poison_scoreboard.py` 六项；任一 FAIL 不写页面。
`index.html` 的角标与死亡证明栏均为 derived-only，缺字段渲染为空——这条在本批已实现。

## 5. 实现项（进 BACKLOG，不在本批施工）

- B-3 补齐 row_gate 四缺陷 + base 分支钉死 gate（触发 12-12）。
- B-5 新增：`register-gate.yml` 从 v0.1 迁到 `check_register_v03` + tag 门（本稿落地为 BACKLOG B-5）。
- B-6 新增：push 成功后触发 scoreboard 重建并校验 7+6 闸（本稿落地为 BACKLOG B-6）。
- B-7 新增：轮询 automation 输出事件队列而非直接写行（本稿落地为 BACKLOG B-7）。

## 6. 诚实边界

- 本稿证明的是「四段可以按现有部件串起来」，**不证明**任一段已经接线、已启用或已跑过。
- B-3 的骨架 fuzz 10/10 是幻影 schema 上的通过，不能引用为真实行上的通过。
- 12-12 前不得声称无人值守已上线；`row_gate` 未上云、workflow 未迁移、重建仍手工。
