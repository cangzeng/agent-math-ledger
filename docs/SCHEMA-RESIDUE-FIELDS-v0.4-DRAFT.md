# 行 schema 残差字段设计（v0.4 草案）

> 状态：本地草案，不进链。待 v0.4 评审节点（2026-12-12）后决定是否入 RULEBOOK-v0.4.md。
> 依据：JUDGMENT-FACTORY.md 第 0 章理论地基（0.2 四层层级表、0.3 两个受理公理）。

---

## 1. 新增字段

在 `protocol_slots` 空槽中落位三字段：

```json
{
  "protocol_slots": {
    "frozen_window": {
      "type": "string",
      "description": "观测窗 T 的 ISO8601 时间区间，如 2026-12-05T00:00:00Z/2026-12-12T00:00:00Z",
      "required_for": ["lane=external"],
      "default": "不适用"
    },
    "tolerance_band": {
      "type": "string",
      "description": "容差带数值或'不涉及'并说明为何，如 ±1e-10 或 '离散命题，无容差'",
      "required_for": ["lane=external"],
      "default": "不适用"
    },
    "direction_stipulations": {
      "type": "string",
      "description": "涉及方向判定时，方向条件在定量界的哪一侧约定，如 '上界在右侧' 或 '不涉及方向判定'",
      "required_for": ["lane=external"],
      "default": "不适用"
    }
  }
}
```

## 2. 迁移注记

| 行类型 | 处理方式 |
|--------|----------|
| 存量行（lane=registry） | 三字段记 "不适用"，不强制补填 |
| 新外部行（lane=external） | 三字段必填，缺失则 checker v0.4 拒收（fail-closed） |
| 存量外部行（0104/0105/0106） | 追溯补填，记 "追溯补填" 标记 |

## 3. 与 residue_declaration 的关系

- `residue_declaration` 是**受理闸输入**（issue 模板字段），用于初筛；
- `frozen_window` / `tolerance_band` / `direction_stipulations` 是**登记行字段**（行 schema），用于存档；
- 受理闸通过后将 `residue_declaration` 的内容映射到行 schema 三字段。

## 4. 映射规则

| residue_declaration 子字段 | 行 schema 字段 | 映射说明 |
|---------------------------|---------------|----------|
| time_freeze | frozen_window | 提取观测窗 T 的 ISO8601 区间 |
| time_freeze | tolerance_band | 提取容差带数值 |
| direction_outside_bound | direction_stipulations | 直接映射 |
| residue_location | （不映射） | 用于受理闸判断残差位置，不入行 schema |

---

*草案版本：v0.1*
*起草日期：2026-12-05*
*状态：本地草案，不进链*
