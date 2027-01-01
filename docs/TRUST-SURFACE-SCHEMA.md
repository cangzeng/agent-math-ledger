# 信任面证书扩展 schema（`aml-trust-surface/v1`）

日期：2027-01-01  
状态：第一轮落地（独立证书 schema + 严格检查器；不修改既有登记行与治理路径文件）

## 1. 定位

`trust_surface` 是证书条目可选附带的一个封闭五元组。它既可以作为独立证书文件（`schema: aml-certificate-trust-surface/v1`）的顶层字段，也可以放入行内 `certificate_status.certificates[]` 的任一证书对象中：

```json
{
  "type": "TrustSurface",
  "trust_surface": {
    "schema": "aml-trust-surface/v1",
    "components": {
      "hash_function": {"pin": "...", "weight": 1.0},
      "verification_kernel": {"pin": "...", "weight": 1.0},
      "firmware_toolchain_bootstrap": {"pin": "...", "weight": 1.0},
      "statement_encoding": {"pin": "...", "weight": 1.0},
      "axiom_set": {"pin": "...", "weight": 1.0}
    },
    "claimed_weight": 5.0
  }
}
```

本轮不修改 `checker/check_register_v03.py`（属于治理路径，且既有行均为空证书或旧结构），强制校验收口在独立检查器 `tools/trust_surface_check.py` 与 `backend-gate.yml` 第 61 步。现有行保持零改动。

## 2. 字段规则

| 字段 | 必填 | 约束 |
| --- | --- | --- |
| `trust_surface.schema` | 是 | 固定 `aml-trust-surface/v1` |
| `trust_surface.components` | 是 | 必须且只能包含五个键：`hash_function`、`verification_kernel`、`firmware_toolchain_bootstrap`、`statement_encoding`、`axiom_set`；缺一、增一均拒 |
| `components.<name>.pin` | 是 | 非空字符串，写明该组件的锚定对象 |
| `components.<name>.weight` | 否，默认 `1` | 有限且严格大于 0 |
| `components.<name>.defect_probability` | 否 | 若给出，在 `(0, 1]` |
| `components.<name>.sharing_ratio` | 否 | 若给出，在 `[0, 1]` |
| `trust_surface.claimed_weight` | 否 | 若给出，必须等于五项权重之和（误差 ≤ `1e-9`） |
| `certificate_id` | 是（独立证书） | 非空字符串 |
| `issued_at` | 否 | 若给出，非空字符串 |

五个键是封闭集合：任何四项真子集都不是信任面，权重和 `W(S)` 是冻结规则下逐字节可复现构建的信任面总权；报告同时给出最小真子集差 `min_i w_i`。

## 3. 可选 `overlap_audit` 块

```json
"overlap_audit": {
  "epsilon": 0.01,
  "kernels": [
    {"id": "kernel-alpha", "p": 0.9, "rho": 0.5, "w": 1.2, "w_prime": 1.199},
    {"id": "kernel-beta",  "p": 0.9, "rho": 0.5, "w": 1.0, "w_prime": 0.999}
  ]
}
```

- `kernels` 至少两项；每项 `id` 唯一，`p ∈ (0, 1]` 为边缘缺陷概率，`rho ∈ [0, 1]` 为共享比例，`w > 0` 为加权截断权重。
- 嵌套冲击模型精确重叠按升序分段闭式计算：
  `F(ρ,p) = a_(1) + Σ_{k=1}^{N-1} (a_(k+1) − a_(k)) C_k + (1 − a_(N)) C_N`，其中 `a_i = ρ_i p_i`、`b_i = (1−ρ_i)p_i`、`c_i = b_i/(1−a_i)`（`a_i=1` 时 `c_i=0`）、`C_k` 为排序后前 `k` 个 `c` 的乘积；报告同时给出乘积下界 `Π p_i`、最小边缘上界 `min p_i`，并校验精确值落在两者之间。
- 等共享概率 `a_i = a` 时，报告无条件乘积值 `B = a + Π_i (p_i − a)` 及是否严格低于精确值。
- 截断输入 `q_i = min(1, w_i p_i)`；仅当每个 `w_i ≥ 1` 且截断值不低估精确值时 `valid_upper_bound=true`；存在 `w_i < 1` 时一律标 `valid_upper_bound=false`，若同时出现 `F(ρ,q) < F(ρ,p)` 则记 `counterexample_observed=true`。
- 给出 `epsilon ∈ [0,1)` 时报告 `lipschitz_bound = N·epsilon`；若同时给出全部 `w_prime`，先校验逐项相对扰动界 `(1−epsilon) w_i ≤ w'_i ≤ (1+epsilon) w_i`，再计算 `q'_i` 与截断值实际变化，校验其不超过 `N·epsilon`。

## 4. 校验命令与样例

```powershell
python tools/trust_surface_check.py --check-cert data/trust-surface-certificate.json
python tools/trust_surface_check.py --selftest
python tools/trust_surface_check.py --poison
```

样例证书 `data/trust-surface-certificate.json` 的五项权重均为 `1`，和 `5`；重叠审计使用 `p=(0.9,0.9), rho=(0.5,0.5), w=(1.2,1.0)`：精确重叠为 `0.818181818…`，无条件乘积值为 `0.6525`，截断值为 `0.9`（合法上界），`epsilon=0.01` 下实际扰动变化 `0.0009 ≤ 0.02`。

## 5. 边界

本 schema 与检查器只覆盖五元组结构、权重和、嵌套冲击模型内的精确重叠与加权截断不等式；不声称对任意相关结构、动态权重、无限核或五组件之外的隐藏组件成立。非嵌套相关模型的最优上界范围见语义落地 16 号文献的 R16 边界登记。
