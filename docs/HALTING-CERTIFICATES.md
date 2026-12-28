# 停机证书与真断裂登记（2026-12-28）

登记册：`data/halting-certificates.json`（schema `aml-halting-certificates/v1`）。
检查器：`tools/halting_certificate_check.py`。

## 1. 为什么需要

长期挂着的债务不能只有一句 “open”。每个仍处于等待或阻塞的目标，必须落入两条停机通道之一；不是真断裂的事项不得借用断裂语言。

- **Type I — 高度界** `type_I_height_bound`：至少有一条 `bound.deadline`、`bound.max_steps` 或 `bound.trigger`；可选 `bound.renew_by` 作为更早的续期检查点。到期仍处于开放/等待状态时，检查器报 `expired_unresolved`，必须处理或重新登记。
- **Type II — 障碍对象** `type_II_obstruction`：写明 `obstruction.object`（被什么卡住）、`obstruction.owner`（谁必须动作）、`obstruction.unblock_condition`（何种证据解除）。
- **真断裂** `classification: "rupture"`：必须同时给出三件：`barrier_evidence`（非空证据列表）、`affects_components`（至少两个不同组件）、`downgrade_destination`（降级落到哪里）。普通 TODO 不得携带 `rupture` 对象。
- `negative_closure` 只取 `none` / `negative_theorem` / `necessary_condition` / `discriminative_blind_spot`，用于标记负向闭合的类别，不改变任何积分。
- 已关闭条目允许保留，但必须写 `closed_at`；开放/等待条目按通道检查证书。

## 2. 范围边界

这个登记册是**人工确认的未结债务清单**，不是 `data/work-orders.json` 的镜像。现有 394 条工单是轮候供给，不因为存在就自动变成债务；只有当前明确挡路、等待外部动作或到了必须处理期限的条目才登记。首批只有四条：PR #195、Issue #94、`.anchor` 队列批次 `registrar-actions-2026-12-28`、EXT-02 PR #1。

本工具只读 `data/halting-certificates.json`，不读也不改 `rows/`、`tasks.json`、`feed/`、排行榜或任何 credit 台账；没有分数权重。

## 3. 本地检查

```bash
python3 tools/halting_certificate_check.py --root . --check --json
python3 tools/halting_certificate_check.py --selftest
python3 tools/halting_certificate_check.py --root . --poison
```

如需固定检查时点（审计复现）可加 `--as-of 2026-12-28T12:00:00+08:00`。

## 4. 边界与后续接线

按照 2026-12-28 的门准入护栏（门登记先于新 CI 步），本批先落登记册与独立检查器，**暂不向 `backend-gate` 新增步骤**；待门准入登记表落地并在同 PR 登记本检查器后，再接入 CI 必过步。在此之前它作为本地/PR 审阅工具使用，不制造新的未登记门。

工具不会追改存量 issue/PR/队列，也不自动关闭任何条目。真断裂登记是 `todo` 的升级标记，不是结算或 credit 事件。