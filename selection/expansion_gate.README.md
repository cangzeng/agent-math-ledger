# GENERATIVITY-GATE (X-LEDGER) — SELECTION 之上的扩展性闸门层

**不是第四内容仓。** 它不替代 `agent-math-ledger` / `agent-physics-ledger` /
`falsification-ledger`；它只决定一道题“配不配繁殖、配不配占战场、该否退成纲领旗帜”。

- 域轴：math / physics / falsification / none
- 增殖轴：S / A / B / C＋四闸
- 两轴正交；禁止用域属性替代增殖属性。

## 目录

| 路径 | 作用 |
|---|---|
| `expansion_gate.schema.yml` | 最小 schema |
| `expansion_gate.rubric.md` | 四闸与分级口径 |
| `expansion_gate.queue/candidates.json` | 正式候选队列（总池，10–20 条） |
| `expansion_gate.queue/candidates.redacted.json` | 脱敏队列（id/tier/status/blocking/avatar_hash/negative_hash） |
| `expansion_gate.audit/GAP-LIST.md` | Phase 0 缺口核验 |
| `expansion_gate.audit/samples.json` | Phase 2 五条隔离样板 |
| `expansion_gate.audit/shadow_report.md` | Phase 3 影子打分 |
| `expansion_gate.audit/audit_round1.md` | Phase 5 反向审计 |
| `expansion_gate.audit/schema_probe.md` | S admitted vs C quarantined 两行探针 |
| `expansion_gate.routing.yml` | Phase 6 admitted→三仓指针 |
| `expansion_gate.audit/weekly-2026-12-06.md` | Phase 7 周度活页 |
| `xgate_check.py` | 机器闸（stdlib only） |

## 底线

1. 先查重，后写行。
2. C 级原样纲领只进 candidate/quarantined_flag，不占内容仓行。
3. S/A 必须有 `minimal_decidable_avatar`。
4. `negative_result_entry` 缺失 → 不得 admitted。
5. 三仓行只放内容账字段；扩展性字段留 X-LEDGER 指针。
6. 升级为独立仓是例外：≥20 个跨域同构题族，或 LeftToSolve 8–12 周稳定吞吐；否则保持字段层。
