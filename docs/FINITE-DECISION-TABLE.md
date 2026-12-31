# 有限判定表模板（F6）

本模板规定：任何在规则文本中引入“数值判定”的动作，必须同时给出一张
**有限判定表**，写清判定空间如何被枚举、每个支撑如何求解、以及无法判定时
输出什么。检查器只做信息级形状检查，不替代数学证明；`UNDECIDED` 不得被
压成 `PASS` 或 `FAIL`。

## 必填字段

| 字段 | 含义 |
|---|---|
| `schema` | 固定为 `aml-finite-decision-table/v1` |
| `table_id` | 本表标识 |
| `rule_id` | 被本表约束的规则标识 |
| `variables` | 变量名列表，长度为 `m` |
| `m` | 变量数 |
| `support_rank` | 支撑秩 `r` |
| `support_size_limit` | 单支撑允许的非零变量数上限 |
| `enumerated_support_count` | 支撑系统总数 `C(m, <= r)` 的枚举值 |
| `support_systems` | 实际枚举出的支撑集合列表 |
| `solution_precision` | `exact_rational` 或 `integer`，禁止浮点近似 |
| `complexity_bound` | 枚举与求解的复杂度上界（文本） |
| `outcomes` | 必须完整包含 `PASS`、`FAIL`、`UNDECIDED` |
| `outcome_semantics` | 三态各自含义 |
| `coerce_undecided_to_pass` | 必须为 `false` |
| `worked_example` | 至少一个变量数、支撑数均非零的演算例 |

枚举公式（支撑非空）：`sum_{k=1..support_size_limit} C(m, k)`。
`support_size_limit` 不得超过 `m`，且 `support_rank` 不超过
`support_size_limit`。

## 演算例（3 变量、2 支撑）

- 变量：`x, y, z`；`m = 3`；`support_rank = 2`；`support_size_limit = 2`。
- 枚举数：`C(3,1) + C(3,2) = 3 + 3 = 6`。
- 支撑系统：`[x]`、`[y]`、`[z]`、`[x,y]`、`[x,z]`、`[y,z]`。
- 精度：`exact_rational`。
- 复杂度上界：至多 6 个支撑系统的精确有理数求解，`O(6 * poly(3))`。
- 三态输出：`PASS`（所有被枚举支撑均满足判定）、`FAIL`（存在支撑不满足）、
  `UNDECIDED`（存在支撑无法在给定时限内判定或输入域未覆盖）；不得把
  `UNDECIDED` 记作 `PASS`。

机器可读演算例见 `data/finite-decision-table-example.json`；检查器为
`tools/finite_decision_table_check.py`。
