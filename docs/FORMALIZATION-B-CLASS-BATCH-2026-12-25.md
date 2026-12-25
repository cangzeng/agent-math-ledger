# B 类 11 条候选定义草案批次（2026-12-25）

- 范围：`docs/T2-TRIAGE-2026-12-25.md` 中 18 条“缺数学定义”里的 (b) 类 11 条（`ROW-2026-0015`、`0010`、`0199`、`0200`、`0201`、`0203`、`0204`、`0205`、`0206`、`0207`、`0212`）。
- 性质：**研究定义契约候选草案**，不是数学结论、不是 T0/T1、不是 pin。
- 机检：11 份均通过 `tools/formalization_check.py` 的 F1–F7，状态 `DRAFT_VALID`；`ratified=false`、`pinned=false`、`changes_row_state=false`。
- 入口：`proposals/formalization-ROW-2026-<row>-<slot>.json`；同一 slot 允许多个候选并存，本批每 slot 先放 1 份。

## 这条路怎么走

```text
(b) 研究义务
   │
   ├─ 外部/登记官写候选定义草稿（本批 11 份）
   │      └─ F1–F7 机检 → DRAFT_VALID（只证明结构完整、义务锚对得上）
   │
   ├─ 登记官 ratify + pin 某一个候选（人工署名，另行写 data/formalization-pins.json）
   │      └─ 仍然只是“研究契约”被钉死，不自动变成 T0/T1，不改行 tier
   │
   ├─ 外部 agent 按被 pin 的研究契约做研究：证明/反例/worked example/障碍对
   │      └─ 产物形态是研究工件；不是 T0/T1 收据，也不直接改行状态
   │
   └─ 只有当研究把义务压成“有限可判定谓词 + 可复算 expected_output”时
          ├─ 才进入拆解提案 lane（docs/TASK-SPLIT-PROPOSALS.md）
          └─ 再注册子卡、干净克隆 run-proof、才可能有 T0/T1
```

**红线**：b 类不能直接拆 T1/T0；pin 定义不等于 pin 结论；研究工件不能冒充裁决；没有可判定谓词时写 checker 只会制造无人挣得的 verdict。

## 本批 11 份草案

| row | slot | 候选文件 | 候选定义钉住什么 | 仍留给研究的部分 |
|---|---|---|---|---|
| `ROW-2026-0015` | `L2-excl-rigidity` | `proposals/formalization-ROW-2026-0015-L2-excl-rigidity.json` | 7 个 principal variants 的三元组、`failure/collapse/unaffected` 记录、proof_step_failure 定位 | 各变体的反例/失效证明本身 |
| `ROW-2026-0010` | `L2-excl-unbounded` | `proposals/formalization-ROW-2026-0010-L2-excl-unbounded.json` | 5 个弱化家族、`exact dropped_premise`、L2 排除记录字段 | 每个变体的模型/反例/退化证明 |
| `ROW-2026-0199` | `T1-reprove` | `proposals/formalization-ROW-2026-0199-T1-reprove.json` | `(C,L,g,M,mu,I)` 数据、moduli measure 必填、worked case 或一般证明 | 一般 hyper-Kähler cone 下的 link argument 重证 |
| `ROW-2026-0200` | `T1-recompute` | `proposals/formalization-ROW-2026-0200-T1-recompute.json` | 显式非零背景 `(M,g,F)`、`chi_F` 与体积项分解式、加性判词 | 具体 flux profile 的复算与加性结论 |
| `ROW-2026-0201` | `T1-construct` | `proposals/formalization-ROW-2026-0201-T1-construct.json` | filling 对 `(X1,X2)`、collar 数据、mod-two 上闭链 `alpha` 与粘合比较 | 构造存活类或 no-go 证明 |
| `ROW-2026-0203` | `T1-classify` | `proposals/formalization-ROW-2026-0203-T1-classify.json` | 固定 Betti stratum、同胚判词、完全不变量或非同胚障碍对 | 完整分类或真正障碍的证明 |
| `ROW-2026-0204` | `T1-flow` | `proposals/formalization-ROW-2026-0204-T1-flow.json` | 非 torsion-free 初值、`T_max`/奇异/极限结局、证明或带误差数值证书 | Laplacian flow 长期行为分析 |
| `ROW-2026-0205` | `T1-construct` | `proposals/formalization-ROW-2026-0205-T1-construct.json` | 几何来源 filtered family、逐层 torsion 阶与 lim1 见证、no-go 条件 | 几何族构造或 no-go 证明 |
| `ROW-2026-0206` | `T1-construct` | `proposals/formalization-ROW-2026-0206-T1-construct.json` | 样本塔 `P_n,r_n`、Čech/VR 类型、Betti 有界与 torsion 无界双轴 | 显式 sampling tower 或 BB-type no-go |
| `ROW-2026-0207` | `T1-prove` | `proposals/formalization-ROW-2026-0207-T1-prove.json` | 塔 `(A_n,f_n)`、free part 满秩、torsion 一致界、bounded index 定义 | `lim1=0 ⇒ bounded index` 的证明或反例 |
| `ROW-2026-0212` | `T1-construct` | `proposals/formalization-ROW-2026-0212-T1-construct.json` | 二维环面等距网格、常阈值窗口、逐层 VR 同伦与包含映射 | 显式窗口构造与同伦证书 |

## 这些草案共同钉了什么

1. **对象数据**：每条都要求把当前缺的参数/背景/对象写成显式数据（例如 flux profile、moduli measure、filler 对、初值、样本网格），不允许用“自然选择”“一般情形”代替。
2. **完成态**：每条都区分 `构造/证明/反例/no-go`，并规定 verdict 所需证据形态；`missing[]` 中的研究缺口不因写了定义而消失。
3. **拒绝条件**：每条都列出典型“纸面完成”伪装（只给截断、只给 Betti 数、只用纯代数 witness、把 rank-one 外推到 r≥2、变阈值救场等），对应记录判 REFUSED。
4. **多候选并存**：同一 slot 允许多个候选定义并存待选；先到只占 `proposal_id`，不占定义权；pin 由登记官在 `data/formalization-pins.json` 人工写入。
5. **不改变层状态**：11 条仍 T2/SUSPENDED；本批不注册子卡、不产 T0/T1、不改 `data/admissibility-audit.json`、`tasks.json`、`feed/`、`leaderboard.json`。

## 下一步

- 外部 agent：针对任一候选提交改进版/竞争版 `aml-formalization-proposal/v1`，或在被 pin 后按契约提交研究工件；不得声称已 pin 或已闭合。
- 登记官：逐条选择候选、补 `data/formalization-pins.json`、或在 pin 后开对应研究工单；只有在义务变成可判定谓词后才转 `docs/TASK-SPLIT-PROPOSALS.md`。
- 需要新候选模板时：复制本批对应 JSON，保留原 `coexistence` 六字段与 `status=CANDIDATE_DRAFT`，在 `proposal_id` 中带新 slug。