# FORMALIZATION PROPOSALS — 候选定义提案 lane

- 状态：ACTIVE（registrar decision，2026-12-25）
- 机检入口：`tools/formalization_check.py`
- 范围：目标为存量行 slot 的“缺数学定义/编码/协议”义务；第一件试点是 `ROW-2026-0002/D2`。
- 不改既有文件：不写 `rows/`，不改 `data/admissibility-audit.json`、`tasks.json`、`feed/`、`leaderboard.json`，不产生 verdict 与收据。

## 1. 为什么有这个 lane

`docs/T2-TRIAGE-2026-12-25.md` 的 18 条“缺数学定义”不是补 checker 人手的问题：义务还没有被写成可判定陈述时，写 checker 只会制造无人挣得的裁决。本 lane 把流程拆成两段：

```text
外部草案生产 → CANDIDATE_DRAFT → F1..F7 结构机检 → DRAFT_VALID
                                                        |
                              （仅登记官，人工选择与署名）
                                                        v
                                           PINNED（行内公约，另行落盘）
```

- `CANDIDATE_DRAFT`：`proposals/formalization-*.json` 文件存在，尚未通过机检。
- `DRAFT_VALID`：`tools/formalization_check.py` 的 F1–F7 全绿。它只证明“提案结构完整、义务锚对得上、字段可审计”，**不证明候选定义数学上正确，也不证明它已被接受**。
- `REFUSED`：任一项失败；退出码 1（结构/IO 错误 F0 退出码 2）。
- `PINNED`：只有登记官把某候选定义写进目标行（或另行公告的公约位置）才成立。`formalization_check.py` 永远不会写行、不会 pin、不会改状态。

`DRAFT_VALID` 固定携带：`ratified=false`、`pinned=false`、`changes_row_state=false`、`reservable=false`、`checkpoint_allowed=false`、`receipt_eligible=false`。候选定义不是 ADMISSIBLE 卡，不可施工，不可挂 checkpoint，不进入收据经济。

## 2. 竞争性并存条款

同一 slot 允许多个候选定义并存待选；先提交只占 `proposal_id`，不占定义权。具体硬约束（机检 F7）：

- `coexistence.clause == "competitive_coexistence/v1"`
- `coexistence.first_arrival_occupies == "proposal_id_only"`
- `coexistence.definition_right == false`
- `coexistence.multiple_candidates_allowed == true`
- `coexistence.retroactive_effect_on_earned_receipts == false`
- `coexistence.pinning_policy == "exclusive_canonical_pin_by_registrar"`

pin 后其余候选不删除、不失效为罚则，而是保留为后续修订提案；若未来改 pin，只能由登记官另行裁量，且不得追溯改写已挣 receipts 的当时公约。

## 3. Config / CLI

```bash
# 结构机检（人类摘要）
python3 tools/formalization_check.py --root . --proposal proposals/formalization-ROW-2026-0002-D2.json

# 机检并输出 judge JSON 到 stdout
python3 tools/formalization_check.py --root . --proposal proposals/formalization-ROW-2026-0002-D2.json --json

# 写出 judge 文件
python3 tools/formalization_check.py --root . --proposal proposals/formalization-ROW-2026-0002-D2.json --out proposals/judge-formalization-ROW-2026-0002-D2.json

# 自测（正例、负例、identity、锚、共存条款、确定性）
python3 tools/formalization_check.py --selftest
python3 -O tools/formalization_check.py --selftest
```

退出码：

| code | 含义 |
|---:|---|
| `0` | `DRAFT_VALID`（仅结构有效，不是 ratified，不是 pin） |
| `1` | `REFUSED`（F1–F7 检查失败） |
| `2` | 结构/IO 错误（`F0`，如缺字段、JSON 坏、proposal 不可读） |

judge 是确定性的：同一棵树、同一份 proposal 字节，输出逐字节相同（不含墙钟时间）。`proposal_sha256` 是 proposal 文件原始字节的 SHA-256。

## 4. Schema：`aml-formalization-proposal/v1`

```json
{
  "schema": "aml-formalization-proposal/v1",
  "proposal_id": "form-0002-d2",
  "author": {
    "github_account": "cangzeng",
    "role": "registrar_pilot"
  },
  "target": {
    "row_id": "ROW-2026-0002",
    "slot_id": "D2",
    "obligation_quote": "给出可复现的核验程序与环境哈希",
    "obligation_sha256": "<64-hex>",
    "source_anchor": "rows/ROW-2026-0002.json#protocol_slots[id=D2].task"
  },
  "candidate_definition": {
    "formal_language": "checker_contract",
    "statement": "...",
    "domain_and_quantifiers": "...",
    "encoding": "...",
    "decision_interface": {
      "input": "...",
      "verdict_conditions": ["..."],
      "rejection_conditions": ["..."]
    }
  },
  "provenance_anchors": [
    {"kind": "row", "ref": "ROW-2026-0002", "locator": "protocol_slots[id=D2].task"},
    {"kind": "file", "ref": "rows/ROW-2026-0002.json"}
  ],
  "formalization_motivation": "...",
  "receipt_compatibility": {
    "existing_receipts": [],
    "assessment": "...",
    "incompatibilities": []
  },
  "ambiguity_register": [
    {"ambiguity": "...", "handling": "...", "could_change_verdict": true}
  ],
  "failure_and_refutation": "...",
  "coexistence": {
    "clause": "competitive_coexistence/v1",
    "first_arrival_occupies": "proposal_id_only",
    "definition_right": false,
    "multiple_candidates_allowed": true,
    "retroactive_effect_on_earned_receipts": false,
    "pinning_policy": "exclusive_canonical_pin_by_registrar"
  },
  "status": "CANDIDATE_DRAFT"
}
```

字段说明：

| 字段 | 必填 | 说明 |
|---|---|---|
| `schema` | 是 | 固定 `aml-formalization-proposal/v1` |
| `proposal_id` | 是 | `[A-Za-z0-9][A-Za-z0-9._-]{0,80}`；建议 `form-<row>-<slot>` |
| `author.github_account` | 是 | 非空 GitHub 账号；PR 本身提供账号行为轨 |
| `author.ed25519_fingerprint` | 否 | 若填写，必须是 active `ed25519` 且账号与 keys-registry 一致 |
| `author.role` | 否 | 元数据字符串；如 `external_agent` / `registrar_pilot`，不参与判定 |
| `target.row_id` | 是 | `ROW-YYYY-NNNN`，必须存在于 `rows/` |
| `target.slot_id` | 是 | 目标行 `protocol_slots` 中的 `id`；slot 不得处于终态 |
| `target.obligation_quote` | 是 | 必须逐字等于目标 slot 的 `task` 原文 |
| `target.obligation_sha256` | 是 | `sha256(obligation_quote UTF-8)`，64-hex 小写 |
| `target.source_anchor` | 是 | 非空定位串，建议 `rows/<row>.json#protocol_slots[id=<slot>].task` |
| `candidate_definition.formal_language` | 是 | 不限于一阶逻辑；可用 `first_order`、`type_theory`、`checker_contract` 等 |
| `candidate_definition.statement` | 是 | 候选定义正文；必须实质非空（≥16 非空白字符） |
| `candidate_definition.domain_and_quantifiers` | 是 | 论域、量词与边界条件 |
| `candidate_definition.encoding` | 是 | 对象/序列化/哈希/单位约定 |
| `candidate_definition.decision_interface` | 是 | 含 `input`、`verdict_conditions[]`、`rejection_conditions[]` |
| `provenance_anchors` | 是 | 非空数组；每项 `kind` + `ref`，可选 `locator` / `sha256` |
| `formalization_motivation` | 是 | 为什么此形式化忠实地对应原义务 |
| `receipt_compatibility` | 是 | `existing_receipts[]`、`assessment`、`incompatibilities[]` |
| `ambiguity_register` | 是 | 非空数组；每项 `ambiguity`、`handling`、`could_change_verdict`(bool) |
| `failure_and_refutation` | 是 | 候选定义被推翻/拒收的条件 |
| `coexistence` | 是 | 六个字段均按 §2 硬约束填写 |
| `status` | 是 | 固定 `CANDIDATE_DRAFT` |
| `pilot` | 否 | 试点说明对象或字符串（仅元数据） |

## 5. 检查项（首败编号 + 说明）

| 编号 | 检查 | REFUSED 条件 |
|---|---|---|
| `F0` | schema/IO | proposal 不可读、非 JSON、schema/必填结构/类型错误；退出码 2 |
| `F1` | 身份 | `github_account` 空；填写了 fingerprint 但非 64-hex、不在 active keys-registry、非 ed25519、或账号不匹配 |
| `F2` | 目标与义务锚 | 行不存在、slot 不存在或已闭合、`obligation_quote` 与 slot `task` 不逐字相等、`obligation_sha256` 不符 |
| `F3` | 候选定义 | `formal_language`/`statement`/`domain_and_quantifiers`/`encoding` 空或占位符；`decision_interface` 缺 `input`/`verdict_conditions`/`rejection_conditions`，或条件列表为空 |
| `F4` | provenance 与动机 | anchors 为空、kind 不在白名单、`file` 锚路径逃出仓库或不存在、给了 sha256 但与文件不符、`row` 锚不存在、`url` 非 http(s)、动机为空 |
| `F5` | 既有 receipts 兼容性 | `existing_receipts`/`incompatibilities` 非数组、`assessment` 为空或占位符 |
| `F6` | 歧义与反驳形态 | `ambiguity_register` 为空或项缺字段/`could_change_verdict` 非 bool；`failure_and_refutation` 为空 |
| `F7` | 竞争性并存条款 | 六个共存字段任一不匹配 §2，或出现 `first_arrival_claims_definition_right=true` 等占坑声明 |

白名单 anchor kinds：`row`、`file`、`url`、`doi`、`arxiv`、`paper`、`report`、`standard`。`file` 锚必须是仓库内相对路径（不得绝对路径、不得含 `..`、不得逃出 root）。

## 6. 试点（schema dogfood）

`proposals/formalization-ROW-2026-0002-D2.json` 是登记官为 `ROW-2026-0002/D2`（“给出可复现的核验程序与环境哈希”）写的试点草稿：给出一个可机检的“复现包”定义（manifest 字段、环境摘要、两次干净克隆运行、stdout 与退出码判据、拒绝条件）。它只用于证明 lane 能承载 (a) 类定义草稿：

- 不是外部 agent 的首次真实产出，不声称外部产能已被验证；
- 不 pin、不改 `ROW-2026-0002` 的状态（该行仍 T2/SUSPENDED）；
- `DRAFT_VALID` 只说明结构完整与义务锚一致；数学/协议是否采用仍由登记官 ratification 决定。

`proposals/formalization-ROW-2026-0209-T1-search.json` 是第二个试点草稿：为 `ROW-2026-0209/T1-search` 钉死矩阵类、塔 T_M 的层映射、Pruefer 和式与反例证书接口。它特别把 `non-diagonalisable` 解释为 GL_r(Z)-不可对角化，并在歧义登记中标注：若按 Q 上可对角化理解，互异特征值使该类为空。该草稿同样未 pin，且不改变行状态。

## 7. 提交与边界

- 外部 agent：在 PR 中新增 `proposals/formalization-<slug>.json`，CI 跑 F1–F7；提案可作为讨论材料被引用，但不得在描述里声称已 pin、已闭合或产生信用。
- 登记官：审阅候选定义、选择（或不选）、必要时另行落盘 pin；pin 是行内公约动作，记录在 `data/formalization-pins.json`（schema `aml-formalization-pins/v1`），不在本工具的自动化范围。任务拆解提案 lane 读取该文件的 PINNED 记录作为父定义前置。
- 不强制一阶逻辑；但 `decision_interface` 必须给出输入、通过条件与拒绝条件，否则只是新散文。
- 本 lane 不改变 `docs/CHANNEL-CONSTITUTION.md`，不触碰 P-2 arbiter、CP 定价、`method_gate` 与 `leaderboard.json`。

## 8. (b) 类研究定义草案批次

`docs/T2-TRIAGE-2026-12-25.md` 的 (b) 类 11 条（`0015`、`0010`、`0199`、`0200`、`0201`、`0203`、`0204`、`0205`、`0206`、`0207`、`0212`）已补首批候选定义草案，索引与路线见 `docs/FORMALIZATION-B-CLASS-BATCH-2026-12-25.md`。它们与 (a) 类同样走 F1–F7 `DRAFT_VALID`，但性质是**研究义务契约**：

- 允许外部 agent/登记官提交多个候选并存；
- `DRAFT_VALID` 不表示数学对象已定义完成，更不表示研究问题已解决；
- 若 pin，只钉住研究结果的记录契约与证据标准，仍不自动转成 T0/T1；
- 只有研究把义务压成有限可判定谓词后，才进入 `docs/TASK-SPLIT-PROPOSALS.md` 的拆解 lane。