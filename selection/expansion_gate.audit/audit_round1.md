# 反向审计 Round 1 — 2026-12-06

抽样：admitted 8 抽 2（XG-0001、XG-0007）；rejected 1 抽 1（XG-0014）；另抽 screening 1（XG-0008）。

| 对象 | 检查 | 结论 |
|---|---|---|
| XG-0001 | avatar `ROW-2026-0158` 存在；child 3 非同义；base 3；negative entry 同行 | PASS |
| XG-0007 | avatar `PHY-0044` 存在；child 3；base 2；negative entry 同行 | PASS，advisory：PHY-0044 `d_deficit=1`，内容法院仍 SUSPENDED；X-Gate 只判扩展性 |
| XG-0014 | 与 `ROW-2026-0092` 同对象；status=rejected；blocking item 写明 | PASS |
| XG-0008 | A 级扩展性够；但 `closure_actor=self`、外部验证缺失 | PASS，保持 screening，不升 admitted |

## 违规扫描

- “和稀泥评分”：0
- 证据不可复查：0（S/A 全部有 avatar 指针）
- 用域属性替代增殖属性：0
- B 级名题冒充 A：0
- C 级原样纲领进三仓：0

## 结论

无 blocking 回打；1 条 advisory（XG-0007 的内容法院状态与 X-Gate 状态分离）。`xgate_check.py` 0 findings。
