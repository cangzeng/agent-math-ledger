# ITERATION 2026-12-16 — 迭代账（机器生成）

窗口 2026-12-12 → 2026-12-16；base `b32dd18` → local head `8b72bae`；remote head `318ea51` 采样于 2026-12-16T05:06:52Z。

| 类 | id | 名称 | base | now | 证据来源 |
|---|---|---|---|---|---|
| 产出 | D-tools | 工具在役数（tools/*.py） | 26 | 41 | `tools/*.py` |
| 产出 | D-checkers | 校验脚本数（checker/*.py） | 19 | 22 | `checker/*.py` |
| 产出 | D-rows | 登记行数（rows/*.json） | 203 | 209 | `rows/*.json` |
| 产出 | D-docs | 文档数（docs/*.md） | 66 | 89 | `docs/*.md` |
| 产出 | D-data | 机读登记件数（data/*.json） | 12 | 18 | `data/*.json` |
| 产出 | D-guards | 安全属性条数（guardedness properties） | null | 21 | `data/machine-guardedness.json → properties` |
| 产出 | D-orders | 工单数（work-orders.orders） | 148 | 148 | `data/work-orders.json → orders` |
| 产出 | D-rules-added | 窗内规则新增数（rules-ledger added） | null | 0 | `data/rules-ledger.json → added` |
| 产出 | D-rules-retired | 窗内规则退役数（rules-ledger retired） | null | 0 | `data/rules-ledger.json → retired` |
| 能力 | D-conversion | 概念→工件转化（每条指向落地产物） | null | 6 | 6 条带 link（见下） |
| 文化 | D-correction | 公开自我更正（只计带 link 的） | null | 4 | 4 条带 link（见下） |

## 概念→工件转化（每条指向落地产物） 的带链证据（D-conversion）

- 0A-thm6.7 → tools/vacuity_check.py — https://github.com/cangzeng/agent-math-ledger/blob/main/tools/vacuity_check.py
- 判词13 五元分类 → data/machine-guardedness.json — https://github.com/cangzeng/agent-math-ledger/blob/main/data/machine-guardedness.json
- C6 收据→可复算摘要门 → tools/provenance_selftest.py — https://github.com/cangzeng/agent-math-ledger/blob/main/tools/provenance_selftest.py
- corpus 3/20 事实 → tools/supply_meter.py — https://github.com/cangzeng/agent-math-ledger/blob/main/tools/supply_meter.py
- 写入唯一性 → tools/guard_dupe.py — https://github.com/cangzeng/agent-math-ledger/blob/main/tools/guard_dupe.py
- 迭代仪表 → tools/iteration_snapshot.py — https://github.com/cangzeng/agent-math-ledger/blob/main/tools/iteration_snapshot.py

## 公开自我更正（只计带 link 的） 的带链证据（D-correction）

- C6 自有导出件更正（单位混淆） — https://github.com/arc-open-governance/agent-consequence-challenge/issues/6#issuecomment-7666521151
- 确认帖重复的自标注（7684869278） — https://github.com/arc-open-governance/agent-consequence-challenge/issues/6#issuecomment-7684869278
- 两红门判为换行符、明确不重签（回执 §9） — https://github.com/cangzeng/agent-math-ledger/blob/main/docs/agility-receipt-2026-12-14.txt
- TS-key-06 human→policy 分类改判 — https://github.com/cangzeng/agent-math-ledger/blob/main/docs/GUARDEDNESS-2026-12-13.md

本表由 `tools/iteration_snapshot.py` 自 `data/iteration-registry.json` 生成，手改无效。
