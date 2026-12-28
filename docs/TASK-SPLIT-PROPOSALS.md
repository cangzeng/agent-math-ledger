# TASK-SPLIT PROPOSALS — 任务拆解提案 lane

- 状态：ACTIVE（registrar decision，2026-12-25）
- 机检入口：`tools/task_split_check.py`
- 父定义 pin 登记：`data/formalization-pins.json`
- 第一条样机：`proposals/split-ROW-2026-0209-T1-search.json`（父 `ROW-2026-0209/T1-search`）
- 不改既有行：不写 `rows/`，不改 `data/admissibility-audit.json`、`tasks.json`、`feed/`、`leaderboard.json`，不产生 verdict 与收据。

## 1. 这条 lane 解决什么

`docs/FORMALIZATION-PROPOSALS.md` 能把“缺数学定义”的 T2 义务变成候选定义草稿，但候选定义本身不是可施工卡。本 lane 在候选定义被登记官 pin 之后，允许外部 agent 提交**任务拆解提案草稿**：把一条已 pin 的父义务拆成若干子项，每个子项明确它只是 T0/T1 候选，还是仍为 T2/T3 并写明缺什么。

```text
外部草案生产 → SPLIT_DRAFT → S1..S6 结构机检 → SPLIT_DRAFT_VALID
                                                         |
                                   （仅登记官，人工核签语义覆盖性）
                                                         v
                                     子卡注册 + 干净克隆 run-proof 通过
                                                         |
                                                         v
                                     才有真实的 T0/T1（不是本工具自动产生）
```

硬边界：

- **父定义必须已 pin**：`data/formalization-pins.json` 中要有 `state=PINNED` 的同 row/slot 记录，且 `proposal_sha256` 与 pin 住的 `proposals/formalization-*.json` 字节一致；否则 `S2 REFUSED`。
- **子项只是候选**：`T0_CANDIDATE` / `T1_CANDIDATE` 必须携带 `pinned_command`、`expected_output`、`expected_output_provenance`、`certificate_format`；`T2` / `T3` 必须写明 `missing[]`，且不得携带 `pinned_command` / `expected_output` 冒充可运行。机检不执行命令、不验证数学真伪、不检查语义覆盖性；语义覆盖性由登记官人工核签。
- **`SPLIT_DRAFT_VALID` 固定携带**：`semantic_ratification_required=true`、`children_registered=false`、`t0_created=false`、`t1_created=false`、`changes_row_state=false`、`reservable=false`、`checkpoint_allowed=false`、`receipt_eligible=false`。
- **不把父行降级**：拆解提案不改变 `ROW-2026-0209` 当前 T2/SUSPENDED 状态；子卡注册是下一步独立动作，必须另过 run-proof。

## 2. 为什么父定义必须先 pin

拆解提案要引用父定义里的论域、矩阵类、层映射或编码约定；如果父定义还在竞争性并存阶段，同一个子命令可能对应两套不同父定义。机检 S2 因此把 `pin_id` 与 `proposal_sha256` 作为硬前置：提案只能拆一个已经由登记官选定并署名的定义版本。

pin 登记文件 `data/formalization-pins.json` 目前只有第一条例：

```json
{
  "schema": "aml-formalization-pins/v1",
  "pins": [
    {
      "pin_id": "pin-0209-t1-search-2026-12-25",
      "row_id": "ROW-2026-0209",
      "slot_id": "T1-search",
      "definition_proposal_id": "form-0209-t1-search-pruefer",
      "proposal_path": "proposals/formalization-ROW-2026-0209-T1-search.json",
      "proposal_sha256": "16deaecc1f2e1209e5d70410c0f0a2e0d7bec2d0898a280c72231d0d2eb7ad1c",
      "obligation_sha256": "40513d2bf07347e8fbd3f658dca636ab1b51c369fbc3dd05cd86046dd9628ee9",
      "state": "PINNED",
      "ratified_by": "cangzeng",
      "ratified_at": "2026-12-25T09:41:00+08:00",
      "authority": "registrar pilot decision on user instruction 2026-12-25"
    }
  ]
}
```

该 pin 只钉住候选定义的解释（含 `non-diagonalisable` 取 GL_r(Z)-不可对角化），不改行 tier/state，不产生子卡或收据。

## 3. Schema：`aml-task-split-proposal/v1`

```json
{
  "schema": "aml-task-split-proposal/v1",
  "proposal_id": "split-0209-t1-search-pilot",
  "author": {"github_account": "cangzeng", "role": "registrar_pilot"},
  "parent": {
    "pin_id": "pin-0209-t1-search-2026-12-25",
    "row_id": "ROW-2026-0209",
    "slot_id": "T1-search",
    "definition_proposal_id": "form-0209-t1-search-pruefer",
    "obligation_quote": "<must equal slot.task verbatim>",
    "obligation_sha256": "<sha256 of quote UTF-8>",
    "source_anchor": "rows/ROW-2026-0209.json#protocol_slots[id=T1-search].task"
  },
  "children": [
    {
      "child_id": "C1-enumerate-2x2-box2",
      "statement": "...",
      "target_tier": "T0_CANDIDATE",
      "pinned_command": "python checker/pruefer_matrix_enum.py --r 2 --bound 2",
      "expected_output": "...",
      "expected_output_provenance": {"kind": "script", "ref": "checker/pruefer_matrix_enum.py", "sha256": "<64-hex>"},
      "certificate_format": "...",
      "dependencies": [],
      "coverage_role": "CONTRIBUTES"
    },
    {
      "child_id": "C2-...",
      "statement": "...",
      "target_tier": "T2",
      "missing": ["..."],
      "dependencies": [],
      "coverage_role": "CONTRIBUTES"
    }
  ],
  "coverage": {
    "claim": "...",
    "semantics": "...",
    "logical_relation": "PARTIAL",
    "partial_only": true,
    "registrar_must_ratify_semantics": true,
    "unproved_assumptions": ["..."]
  },
  "coexistence": {
    "clause": "competitive_coexistence/v1",
    "first_arrival_occupies": "proposal_id_only",
    "definition_right": false,
    "multiple_candidates_allowed": true,
    "retroactive_effect_on_earned_receipts": false,
    "pinning_policy": "exclusive_canonical_pin_by_registrar"
  },
  "status": "SPLIT_DRAFT"
}
```

必填字段：

| 字段 | 说明 |
|---|---|
| `author.github_account` | 非空 GitHub 账号；PR 提供账号行为轨 |
| `parent.*` | 必须与 `rows/<row>.json` 当前 slot task、`data/formalization-pins.json` 的 PINNED pin、被 pin 的 formalization 提案逐字/逐字节对上 |
| `children[].child_id` | 唯一；`[A-Za-z0-9][A-Za-z0-9._-]{0,80}` |
| `children[].statement` | 至少 8 个非空白字符；描述子任务，不写 verdict |
| `children[].target_tier` | `T0_CANDIDATE` / `T1_CANDIDATE` / `T2` / `T3` |
| `children[].coverage_role` | `AND` / `OR` / `CONTRIBUTES` |
| `children[].dependencies` | 同提案内 child_id 数组；不得自依赖或成环 |
| `coverage.logical_relation` | `EQUIVALENT` / `SUFFICIENT` / `PARTIAL`；`EQUIVALENT` 时 `partial_only` 必须 false |
| `status` | 固定 `SPLIT_DRAFT` |

T0/T1 候选额外必填：

- `pinned_command` 与 `expected_output` 非空；
- `expected_output_provenance`：`kind` 在白名单 `row/file/url/doi/arxiv/paper/report/standard/script` 内；`file`/`script` 锚必须是仓库内相对路径、存在且 `sha256` 与文件字节一致；`row` 锚必须存在；`url` 必须 http(s)；
- `certificate_format` 非空；
- 不得携带非空 `missing[]`（有缺口的只能是 T2/T3）。

T2/T3 额外必填：

- `missing[]` 非空字符串数组；
- 不得携带 `pinned_command` 或 `expected_output`（避免“纸面可运行”）。

## 4. 检查项（首败编号 + 说明）

| 编号 | 检查 | REFUSED 条件 |
|---|---|---|
| `S0` | schema/IO | 非 JSON、schema/必填结构/状态错误；退出码 2 |
| `S1` | 身份 | `github_account` 为空或占位符 |
| `S2` | 父定义 pin | `rows/` 无行、无 slot、slot 已闭合、quote 或 sha 不符；pin 不存在、非 `PINNED`、row/slot/提案 id 不匹配、obligation hash 不匹配、被 pin 提案路径逃出仓库/不存在/字节 sha256 不匹配、提案内目标不匹配 |
| `S3` | 子项结构 | children 为空/超 64、child_id 非法或重复、statement 太短、tier/role 不在枚举、dependencies 非数组/不存在/自依赖/成环 |
| `S4` | tier 宣称 | T0/T1 缺 command/expected_output/certificate_format/provenance、provenance 锚非法或 sha 不符、带 `missing[]`；T2/T3 缺 `missing[]`、或带 command/expected_output |
| `S5` | 语义覆盖声明 | claim/semantics 太短、logical_relation 非法、partial_only 非 bool、`EQUIVALENT` 且 `partial_only=true`、`registrar_must_ratify_semantics` 不为 true、unproved_assumptions 非数组 |
| `S6` | 共存条款 | 六字段任一不匹配，或出现 `first_arrival_claims_definition_right=true` 等占坑声明 |

机检不检查：数学正确性、子项语义覆盖是否真的充分、子命令是否能跑出 expected_output、expected_output 是否由正确算法产生。这些要靠登记官人工核签与干净克隆 run-proof。

## 5. Config / CLI

```bash
# 结构机检（人类摘要）
python tools/task_split_check.py --root . --proposal proposals/split-ROW-2026-0209-T1-search.json

# 机检 JSON
python tools/task_split_check.py --root . --proposal proposals/split-ROW-2026-0209-T1-search.json --json

# 写出 judge 文件
python tools/task_split_check.py --root . --proposal proposals/split-ROW-2026-0209-T1-search.json --out proposals/judge-split-ROW-2026-0209-T1-search.json

# 自测（正例、负例、pin 破坏、层级宣称、覆盖声明、确定性）
python tools/task_split_check.py --selftest
python -O tools/task_split_check.py --selftest
```

退出码：

| code | 含义 |
|---:|---|
| `0` | `SPLIT_DRAFT_VALID`（仅结构有效，不是子卡注册，不是 T0/T1） |
| `1` | `REFUSED`（S1–S6 失败） |
| `2` | 结构/IO 错误（`S0`） |

## 6. 第一条样机：`ROW-2026-0209/T1-search`

父行是 `FGC-Q8`，父 slot 原文：

> Test the Pruefer summand formula on non-diagonalisable integer matrices with distinct eigenvalues; print any counterexample.

候选定义（已 pin 为 `pin-0209-t1-search-2026-12-25`）把矩阵类钉为：

- `r` 阶整数矩阵，`r≥2`；特征多项式在 `Z` 上分裂为互异一次因子，且 `|λ_i|≥1`；
- `non-diagonalisable` 取 **GL_r(Z)-不可对角化**（不存在整格本原特征向量基，行列式绝对值不为 1）；若不这样解释，互异特征值在 `Q` 上必然可对角化，搜索类为空；
- 塔 `T_M` 每层 `Z^r`，转移映射恒为 `M`；`lim¹ T_M = coker δ`；
- `Pruefer` 和式为 `lim¹ T_M ≅ ⊕_{i:|λ_i|≥2} Z_{|λ_i|}/Z`。

样机拆解（`proposals/split-ROW-2026-0209-T1-search.json`）机检结果（提案机检时点）：

```text
TASK-SPLIT SPLIT_DRAFT_VALID parent=ROW-2026-0209/T1-search pin=pin-0209-t1-search-2026-12-25 children=3 semantic_ratification_required=true children_registered=false t0_created=false
```

2026-12-28 登记动作已单独落地：`C1-enumerate-2x2-box2` 注册为 T0（clean-clone run-proof 通过，`data/run-proof.json`），`C2-counterexample-certificate-verifier` 注册为 T2 研究定义卡并生成 OPEN T2 action，`C3-small-r-decision` 仍未注册；详见 `docs/REGISTRATION-2026-12-28-0209-CHILDREN.md`。提案文件本身未改。

三个子项：

| child_id | tier | 内容 | 状态 |
|---|---|---|---|
| `C1-enumerate-2x2-box2` | `T0` | 枚举 `[-2,2]` 内 2×2、互异整数特征值、`|λ|≥1`、GL_2(Z)-不可对角化的矩阵 | 已注册为 T0（2026-12-28，clean-clone run-proof 通过）；命令 `python3 checker/pruefer_matrix_enum.py --r 2 --bound 2`，期望输出 `PRUEFER_ENUM r=2 bound=2 count=92 list_sha256=493e4bf5...`；`claim_ceiling=NO_CLAIM` |
| `C2-counterexample-certificate-verifier` | `T2` | 实现反例证书 `(M, Lambda, W)` 的验证器，拒绝截断/启发式证据 | 已注册为 T2 研究定义卡（2026-12-28，OPEN action `T2-ACT-ROW-2026-0209-C2-counterexample-certificate-verifier`）；缺 `cert_schema`、缺 `lim¹` 非同构验证器，缺有限障碍与截断一致性的区分 |
| `C3-small-r-decision` | `T3` | 对有限盒 `S_B` 决定是否所有 `M` 满足 `Phi(M)` | 未注册；需证明或认证穷尽，不能由枚举冒充 |

样机的 `coverage.logical_relation` 是 `PARTIAL`，`partial_only=true`：它明确声称“这只是拆解入口”，不声称三个子项合起来已覆盖父义务。提案本身没有子卡注册、没有 tier 变化、没有收据；后续 C1/C2 登记（2026-12-28）见 `docs/REGISTRATION-2026-12-28-0209-CHILDREN.md`，父槽 `T1-search` 仍保持开放与 material debt。

## 7. 提交与边界

- 外部 agent：在 PR 中新增 `proposals/split-<slug>.json`，CI 跑 S1–S6；不得在 PR 描述声称已注册子卡、已升级 T0/T1、已闭合或已产收据。
- 登记官：审阅拆解语义（覆盖是否充分、子命令是否真是 T0/T1、`missing[]` 是否诚实），必要时调整父定义 pin 或拒绝；子卡注册与 run-proof 是后续独立动作。
- 不改 `docs/CHANNEL-CONSTITUTION.md`，不触碰 P-2 arbiter、CP 定价、`method_gate` 与 `leaderboard.json`。
- 本 lane 不自动 pin 任何定义；pin 文件只由登记官人工写入并随 PR 合并生效。