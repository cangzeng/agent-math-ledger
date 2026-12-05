# 裁决文书：外部行证书颁发规则（Q-001）

**文书编号**: ADJ-2026-001
**裁决对象**: v0.4 规则书候选条款 —— 外部行（lane=external）的证书由谁颁发
**先例行**: ROW-2026-0104（SRG-KEM 迹恢复正确性，VERIFIED，closure_actor=self）
**裁决日期**: 2026-12-05
**裁决人**: cangzeng（操作员）+ side agent 起草
**状态**: 裁决已下，待 v0.4 规则书吸收（12-12 评审节点）
**前置约束**: 不动 v0.3 冻结期（2026-12-05 打 tag / 2026-12-12 生效）；本裁决为 v0.4 候选条款的先行裁决，冻结期内以 `closure_actor` 字段显形落地，不改 checker v0.3 代码。

---

## 0. 裁决量化纪律（AUDITING.md §5 先行）

**成立比例：100%；单方胜负：操作员胜（登记员侧机器复算 only 不成立，委托方自检可登记但须显形）。**

- 争议点：外部行的 VERIFIED 证书，是只接受登记员侧机器复算，还是接受委托方自检？
- 裁决：委托方自检**可登记**，但必须挂 `closure_actor: "self"` 显形标记，且该标记**永久不可擦除**；无标记的 VERIFIED 仅保留给外部闭合（closure_actor ≠ claimant）。
- 单方胜负判据：登记员侧机器复算 only 方案被否决（成立比例 0%），因为它把"外部行"的登记门槛抬到与登记册行同高，违背 lane=external 的设立初衷（让外部委托方能快速登记、快速被攻击）；委托方自检可登记方案成立（成立比例 100%），但须以显形标记为代价。

---

## 1. 问题陈述

ROW-2026-0104 是登记册首笔 lane=external 行，其 VERIFIED 证书的证据是"自家代码里的自检断言"（`srg_kem.py` 的 `_recover_coefficients` 函数通过 5 组测试向量 + 3 类毒测）。这构成**考官=考生**结构：

- **claimant**（委托方/考生）：cangzeng，声称"SRG-KEM 迹恢复算法正确"。
- **closure actor**（考官）：cangzeng，用自家代码的自检断言闭合了该行。

现行 checker v0.3 只验"VERIFIED 必须有 certificates"，不验证书颁发者身份。AUDITING.md v1.0 确立"检查器是判断唯一来源"，但未规定外部行的证书颁发主体。0104 先例（closure_actor=self + 三道诚实闸）是事实上的混合模式，但**未成文**——工厂开张后每笔外部委托都会撞上这个问题。

---

## 2. 裁决条款（v0.4 候选，先行落地）

### E-1. 外部行证书颁发主体（核心裁决）

外部行（lane=external）的 VERIFIED 证书可由以下主体颁发：

| 颁发主体 | 标记 | 权重 | 可反驳性 |
|---|---|---|---|
| 登记员侧机器复算（registrar-side machine re-computation） | 无标记 | 全额（Pi 10 / U 8 / Sigma 4） | 标准反驳通道 |
| 委托方自检（claimant self-assessment） | `closure_actor: "self"` | 全额，但**显形降级**（见 E-2） | 标准反驳通道 + 显形标记永久不可擦除 |
| 独立第三方（independent third party） | `closure_actor: "<third-party-id>"` | 全额 | 标准反驳通道 |

**裁决**：委托方自检**可登记**，但必须挂 `closure_actor: "self"` 显形标记。无标记的 VERIFIED 仅保留给外部闭合（closure_actor ≠ claimant）。

### E-2. 显形降级（closure_actor=self 的代价）

挂 `closure_actor: "self"` 的行，其 VERIFIED 状态**不降级**（仍是 VERIFIED，不是 SUSPENDED），但承受以下显形降级：

1. **永久标记**：`closure_actor: "self"` 字段**永久不可擦除**，即使后续被独立第三方复算确认，也只能追加 `closure_actor_note` 说明，不得删除原标记。
2. **记分牌显形**：记分牌 Pages 上，该行须以视觉区分（如斜体或灰色）显示，标注"self-assessed"。
3. **反驳优先级**：外部审查员对挂 `closure_actor: "self"` 的行的反驳，**优先处理**（AUDITING.md §3 外部审查员职责）。
4. **权重不变**：记分权重不打折（与登记员侧机器复算同权），因为显形标记已提供足够的信息不对称补偿。

### E-3. 独立第三方闭合（closure_actor ≠ claimant）

若外部行的 VERIFIED 由独立第三方闭合（closure_actor ≠ claimant），则不挂 `closure_actor: "self"` 标记，享受全额权重且无显形降级。这是**外部闭合的奖励通道**，鼓励委托方寻求独立验证。

### E-4. 登记员侧机器复算（registrar-side machine re-computation）

登记员侧机器复算是**最高等级**的证书颁发方式，但**不是外部行的强制要求**。外部行可选择：
- 委托方自检（挂 `closure_actor: "self"`）→ 快速登记，显形降级；
- 独立第三方闭合（closure_actor ≠ claimant）→ 全额权重，无降级；
- 登记员侧机器复算（无标记）→ 最高信任，但登记员有权拒绝（资源有限）。

### E-5. 先例成文（ROW-2026-0104）

ROW-2026-0104 的 `closure_actor: "self"` 标记**追溯有效**，作为本裁决的首个先例。该行的 history 已含 `governance_annotation` 事件，记录裁决过程。后续外部行登记时，checker v0.4 须强制检查：
- 若 `lane == "external"` 且 `state == "VERIFIED"` 且 `closure_actor == claimant`，则 `closure_actor` 字段必须存在且值为 `"self"`；
- 若 `closure_actor` 缺失或值不为 `"self"`，则拒收（fail-closed）。

---

## 3. 裁决理由

### 3.1 为什么否决"登记员侧机器复算 only"

- **门槛过高**：外部行的设立初衷是让外部委托方能快速登记、快速被攻击。若强制登记员侧机器复算，则外部行与登记册行的门槛无差异，lane=external 失去存在意义。
- **资源瓶颈**：登记员侧机器复算需要登记员投入算力/时间，无法扩展到每笔外部委托。
- **违背蚁群原则**：蚁群的核心是"只交换工件、不对话"，登记员侧机器复算本质上是登记员与委托方的对话（委托方提交代码，登记员复算），违背地基。

### 3.2 为什么接受"委托方自检可登记但须显形"

- **快速登记**：委托方自检允许外部委托方在提交代码的同时闭合行，无需等待登记员复算。
- **显形补偿**：`closure_actor: "self"` 标记提供了信息不对称的补偿——读者一眼可知该行是自评，可自主选择是否信任。
- **反驳通道保留**：显形标记不关闭反驳通道，外部审查员仍可反驳，且优先处理。
- **先例成文**：0104 先例已落地，裁决只是追认事实，避免"先例先行、规则滞后"的治理真空。

### 3.3 为什么权重不打折

- **显形已足够**：`closure_actor: "self"` 标记已提供足够的信息不对称补偿，无需再打折权重。
- **鼓励外部委托**：若权重打折，则外部委托方倾向于不登记外部行，转而登记登记册行（无显形标记），违背 lane=external 的设立初衷。
- **反驳同价**：AUDITING.md §3 规定"反驳与通过同价"，若自评 VERIFIED 权重打折，则反驳自评 VERIFIED 的权重也应打折，违背同价原则。

---

## 4. 落地路径

### 4.1 冻结期内（2026-12-05 至 2026-12-12）

- **不改 checker v0.3 代码**（冻结期纪律）。
- **不改 RULEBOOK-v0.3.md**（冻结期纪律）。
- 本裁决文书落档 `docs/ADJUDICATION-EXTERNAL-CERT-ISSUER.md`，作为 v0.4 候选条款的先行裁决。
- ROW-2026-0104 的 `closure_actor: "self"` 标记已落地（commit `a9d3701c`），追溯有效。

### 4.2 v0.4 评审节点（2026-12-12）

- 本裁决文书作为 v0.4 规则书的候选条款，提交评审。
- 若采纳，则起草正式 v0.4 预注册，将 E-1 至 E-5 条款写入 RULEBOOK-v0.4.md。
- checker v0.4 须实现 E-5 的强制检查（fail-closed）。

### 4.3 后续外部行登记

- 自本裁决之日起，所有 lane=external 的 VERIFIED 行，若 closure_actor == claimant，必须挂 `closure_actor: "self"` 标记。
- 未挂标记的自评 VERIFIED 行，checker v0.4 拒收（fail-closed）。

---

## 5. 诚实声明

1. **本裁决是追认事实，不是创造规则**：0104 先例已落地，裁决只是将事实成文，避免治理真空。
2. **本裁决不解决所有问题**：委托方自检的诚实性仍依赖委托方的自律，显形标记只是信息不对称的补偿，不是诚实的保证。
3. **本裁决可被推翻**：若后续发现委托方自检的滥用（如批量自评 VERIFIED 刷分），本裁决可被 v0.5 规则书推翻，改为"登记员侧机器复算 only"。
4. **本裁决不适用于登记册行**：登记册行（lane=registry）仍由登记员侧机器复算闭合，不适用本裁决。

---

## 6. 附件

- **先例行**: ROW-2026-0104.json（commit `a9d3701c`，含 `closure_actor: "self"` + `governance_annotation` history）
- **相关文书**: AUDITING.md v1.0（三角色权限）、RULEBOOK-v0.3.md（Art. 9 自评闭合零权重）、PROPOSAL-v0.4-PHEROMONE-CERT-CHAIN.md（v0.4 候选件）
- **待办队列**: Q-001（本裁决）、Q-002（PDF 锚补挂）、Q-003（0104 独立第三方验证）、Q-004（记分牌 Pages 重建）

---

**裁决人签字**: cangzeng（操作员）
**日期**: 2026-12-05
**状态**: 裁决已下，待 v0.4 规则书吸收
