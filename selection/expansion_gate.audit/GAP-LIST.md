# GAP-LIST.md — Phase 0 缺口核验（2026-12-06）

## 核验对象

三仓 live 行文件的顶层/对象字段，以及现有 SELECTION 文档。

## 实测结果

| 字段 | math 126 | physics 44（local sample 3） | FAL 8 |
|---|---:|---:|---:|
| `tier` | 0 | 0 | 0 |
| `domain_slot` | 0 | 0 | 0 |
| `decidability_gate` | 0 | 0 | 0 |
| `reproduction_gate` | 0 | 0 | 0 |
| `migration_gate` | 0 | 0 | 0 |
| `falsifiability_gate` | 0 | 0 | 0 |
| `minimal_decidable_avatar` | 0 | 0 | 0 |
| `source_vein` | 0 | 0 | 0 |
| `negative_result_entry` | 0 | 0 | 0 |

现有 SELECTION：

- math：`docs/FC-PILOT-SELECTION.md`、`docs/SELECTION-MATH-DEEP.md`、`docs/SELECTION-MATH-CD-DEEP.md`
- physics：`docs/SELECTION-PHYSICS.md`、`SELECTION-PHYSICS-BATCH2/3`
- FAL：`docs/SELECTION-FALSIFICATION.md`、`SELECTION-FAL-DEEP`

它们都是**域内准入标准**（收什么货、怎么锚、怎么查重），没有一条是**增殖能力闸门**。

## 结论

三仓均缺扩展性字段 → 按用户裁决，**不建第四内容仓**，在 `agent-math-ledger/selection/`
下建只读/准独立闸门层 `GENERATIVITY-GATE`（工作名 X-LEDGER）。

- 不改三仓行 schema；
- 不新增内容行；
- 域轴（math/physics/falsification）与增殖轴（S/A/B/C＋四闸）保持正交；
- 闸门只判“配不配繁殖、配不配占战场、该否退成旗帜”，不判内容对错。

## 诚实边界

physics 本地只保留 3 条原件；远端 44 条的 schema 与本地同源。缺口结论以字段存在性为准，
不依赖 44 条的逐条内容。
