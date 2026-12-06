# GENERATIVITY-GATE rubric — 四闸与 S/A/B/C

**不判内容对错。** 只判扩展性与战场资格。

## 四闸

| 闸 | 过 | 不过 |
|---|---|---|
| 可判定 | 有限/递归/半判定至少居一，且有 `minimal_decidable_avatar` | 只有纲领口号；C 级隔离 |
| 繁殖 | 一解合法生成 ≥3 个非同义子问题；`child_count≥3` | 只能横向加实例；降 B |
| 迁移 | 换 ≥2 个基底仍活；`base_count≥2` | 单基底；标 `single_base`，闸不过 |
| 证伪 | 错解/错形式化/过强声称/条件漂移均有入口且能关闭 | 无负结果入口；不得 admitted |

## 分级

- **S**：CANGZENG 已降维的纲领题族。一题生一族，一族跨多域；失败可转 no-go。
- **A**：LeftToSolve 可参数化题族。有复用骨架、能批量生成变体、能接 Lean/tactic 资产。横向扩展为主。
- **B**：LeftToSolve 单点悬赏/Clay 型硬题。prestige 高、繁殖率低；只进 benchmark。
- **C**：CANGZENG 未切口的原样纲领。只作旗帜；`quarantined_flag`，永不自动升级。

## 状态分区

`candidates.json` 是**总池**；每条恰有一个 status；`admitted + screening + candidate + quarantined_flag + rejected + retired + withdrawn + ... = 总池`。`candidate` 是总池里的未决状态，不是总池本身。

## 判定顺序

1. 先查重；命中既有内容行 → `rejected`（duplicate）。
2. 无最小可判定化身 → C 级隔离，不得进三仓。
3. 有化身但繁殖 <3 → 降 B；有化身且繁殖 ≥3 → 继续。
4. 迁移 <2 → 闸不过；≥2 且证伪入口完整 → S/A 可 admitted。
5. `admitted` 且 `domain_slot != none` 才可路由；一题多仓时指定 `primary_domain`，其余 cross-reference。

## 反作弊条款

- 用“物理题”偷渡“不可判定纲领” → 打回。
- 用“域属性”替代“增殖属性” → 打回。
- 用同义改写充 `child_count` → 打回。
- 把 B 级名题写成 A 级 → 打回。
- C 级原样纲领进三仓内容行 → 0 容忍。

## 删除测试

新增字段必须过：删掉它会让闸门误判，才准加。否则保持最小 schema。
