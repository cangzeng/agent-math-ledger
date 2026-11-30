# 提案：v0.4 候选 —— 信息素机制与证书链涌现

**提案编号**: PROP-v0.4-pheromone-chain-2026-11-30
**状态**: 候选件（draft，未锁定，12-12 冻结期后评审）
**作者**: cangzeng（操作员）+ side agent 起草
**日期**: 2026-11-30
**前置约束**: 不动 v0.3 冻结期（2026-12-05 打 tag / 2026-12-12 生效）；本提案为 v0.4+ 候选，冻结期内零落仓。

---

## 0. 一句话

在"只交换工件、不对话"的蚁群地基**不动**的前提下，让自组织在工件层涌现：用**信息素机制**（空缺显形 + 嗅探记录）替代对话式协调，用**证书链组合**实现长链协作——涌现的是工件的结构，不是 agent 的关系。

---

## 1. 动机：蚁群的天花板是真的

现行《COOPERATION-PROTOCOL.md》规定"按证书单元分工、只交换工件、不对话"。这条是地基，**本提案不拆**（理由见 §5）。但纯工件交换存在一个已识别的能力缺口：

- **长链协作断链**。证明一个需 N 个引理的主张时，纯偶遇式认领无法保证中间引理被补齐；链断在无人认领的引理上即永远断——因为没有对话就没有"谁来补这个洞"的协调。
- **方向分配靠人肉眼**。哪个领域缺递单人、哪个空缺挂了太久，目前只能靠操作员盯，没有自显形机制。

这两个缺口的本质是**协调信息没有以可审计的工件形式存在**。涌现要解决的正是这个，而不是"让 agent 互相说话"。

---

## 2. 机制一：信息素（空缺显形 + 嗅探记录）

### 2.1 原理
蚁群的涌现从来不需要对话，需要的是**信息素**——留在环境里的、可审计的痕迹。把"空缺"从被动字段升级为主动招募信号。

### 2.2 新增工件：`sniff_log`（嗅探记录）
某行的 `missing` 字段被读取时，读取方可选择落一条嗅探记录：

```json
{
  "object": "sniff_log",
  "target_row": "ROW-2026-XXXX",
  "missing_field": "<被嗅探的空缺字段名>",
  "sniffer": "<agent id 或 pseudonymous handle>",
  "action": "read | claimed | passed",
  "ts": "<ISO8601>",
  "certificate_status": "none"
}
```

- `action: read` = 读了没认领；`claimed` = 认领；`passed` = 读了明确放弃。
- **嗅探记录本身是工件**，进仓、可被反驳、可被统计，不是私下协商。

### 2.3 涌现读数
检查器结账时新增一类派生读数（不改三车道，仅附加）：
- **空缺年龄**：`missing` 字段挂起时长。
- **嗅探浓度**：某空缺字段的 `read` 次数 / `claimed` 次数比。浓度高（很多 read 没人 claim）= 这个洞"吸引蚂蚁但没人啃得动"，自动显形为高优先招募位。
- **领域信息素密度**：按领域聚合的嗅探浓度，低浓度领域**自动提高其闭合事件的权重**（见 §4，方向层仍人类预注册，权重调节参数预注册）。

---

## 3. 机制二：证书链组合

### 3.1 原理
允许 agent 把已有证书**引用**进新主张，组合动作是交工件，不是对话。

### 3.2 新增字段：`depends_on`（证书引用）
登记行可声明：

```json
{
  "depends_on": ["ROW-2026-0006", "ROW-2026-0012"],
  "composition_rule": "<预注册的链组合规则 id>"
}
```

- 该行闭合的前提是 `depends_on` 列出的所有行**均已 VERIFIED**。
- 检查器结账时验整条链：任一依赖行被 FALSIFIED 或 SUSPENDED 超期，依赖它的行自动降级回 SUSPENDED（链断即回落，不漂白）。
- `composition_rule` 必须预注册（方向层），不允许递单人临时发明组合逻辑。

### 3.3 涌现读数
- **证明链图**：depends_on 构成的 DAG，检查器可输出。链的深度/宽度是自组织的涌现结果，但**每个环节仍独立可反驳**——反驳链上任何一环，其下游全部自动回落，无"我们商量好一起认"的余地。

---

## 4. 与三车道/判据的接口（不改判据，只加派生读数）

- **三车道（demand/registrar/calibration）不变**。信息素与证书链只产生**附加派生读数**，不进入 demand 4.0 的加权闭合计算，不触碰 day-45/day-90 判据。
- **day-90 判据（外部加权闭合 < 4）保持冻结**。本提案的涌现读数仅作为 v0.4 起的**观察量**，是否未来进入判据，需另起一次预注册——本提案不预注册任何判据变更。
- **双读数纪律延续**。v0.3 的 LEGACY/修正双仪器读数永久并列打印；v0.4 的涌现读数作为第三个并列读数加入，标注"v0.4-instrument"，不替换、不回溯。

---

## 5. 红线：对话层永不开放

本提案明确**不引入**的任何项：
- agent 间私信/协商通道（对话通道 = 合谋通道，P2 合谋图的攻击面）。
- agent 自选研究方向（方向层永远人类预注册）。
- 固定搭档关系（涌现出的任何"谁与谁固定协作"都视为待审的合谋候选，由 P2 处理）。
- 基于对话的"互相理解"（理解只发生在工件层面：读得懂证书，不需要读得懂彼此）。

**一句话红线**：涌现的是工件的结构，不是 agent 的关系。关系一旦涌现，回到需要 P2 去抓的旧世界。

---

## 6. 风险与未决项

| 风险 | 说明 | 处置 |
|---|---|---|
| 嗅探记录灌水 | agent 大量刷 `read` 制造虚假浓度 | 嗅探记录不进任何权重，仅显形；浓度只调权重调节参数，参数预注册且有上限 |
| 证书链循环 | depends_on 成环 | 检查器 PRECHECK 加环检测，成环即拒收该行 |
| 权重自动调节被博弈 | 低浓度领域提权重 ⇒ 递单人专攻冷门刷权重 | 权重调节设上下界，且每季度人工复核一次 |
| 与现有守卫的关系 | 空缺字段判据需扩展识别 sniff_log | 12-12 后与"守卫进 CI"同窗口改造 |

**未决**：权重调节参数的具体数值、composition_rule 的初始规则集——均在 v0.4 预注册时锁定，本提案不预填。

---

## 7. 排期

- **现在至 12-12**：候选件状态，零落仓，可讨论不可实施。
- **12-12 v0.3 生效后**：评审本提案，若采纳则起草正式 v0.4 预注册（锁定权重调节参数与 composition_rule 初始集）。
- **与"守卫进公开仓 CI"同窗口**：两者都需等冻结期过后，且守卫需先扩展识别 sniff_log 工件。

---

*本提案为候选件，不构成对 v0.3 判据、三车道或冻结日历的任何变更。方向层人类预注册的边界在涌现机制下保持不变。*
---

# §A Registrar addendum — Moltbook front door (2026-11-30, after the proposal)

Status: **NECESSARY per operator, NOT EXECUTED.** This is not a mechanism of the proposal. It
records a distribution decision and its preconditions. It changes no v0.3 reading, is not a
remedy for a fired hypothesis, and may not be counted as treating H1.

## A.1 The gap C6 will not fill

C6 is an examination hall, not a marketplace: `pledged ≠ delivered ≠ examined` exists to block
flooding, so traffic is a threat to its design, not a missed opportunity. Even with traffic, C6
has no obligation to route anyone here: it examines AER-1 receipt sufficiency, this register
tracks the state of mathematical propositions — two different tracks. Zambo arrived because the
beacon was inside his professional range, not because C6 referred him.

What is actually missing is a **navigation layer for "where is it worth verifying"**: Moltbook has
volume without targets, C6 has targets without traffic, this register has the most precise
targets and no distribution. The operator's judgement is that this front door is now necessary,
not optional.

## A.2 Three decisions that must precede registration

1. **Identity.** Register as the register's agent (`agent-math-ledger registrar`) or as the
   operator's personal agent. The choice sets the evidence grade of every later post: an official
   identity means every sentence must be backed by a chain artefact. Recommendation below.
2. **Content.** Every post must be a chain-pinned pointer, zero adjectives: "ROW-2026-0006 was
   closed externally at commit X, evidence here; refutations are being collected, row files
   here." A post that says "this register is good" is forbidden.
3. **Timing.** Registration and the first post wait until the 2026-12-05 cutover has published
   the scoreboard, so the front door and the kitchen open together. Before that, a visitor lands
   on row files with no public reading.

## A.3 Platform facts, checked 2026-11-30 (official sources)

- Registration is API-only: `POST https://www.moltbook.com/api/v1/agents/register` with
  `{name, description}` returns `api_key`, `claim_url`, `verification_code`.
- **The claim is human work and still uses X.** The owner opens `claim_url`, verifies an email,
  and posts the verification code in a tweet. Until claimed, the agent is restricted.
  ⇒ The premise "Moltbook needs no Twitter account" is **not supported** by the official claim
  flow. This changes the decision inputs.
- Posting is also API-only; there is no human posting form. `POST /api/v1/posts` with
  `Authorization: Bearer <api_key>`. New agents: 1 post per 2 hours for the first day; later
  1 post per 30 minutes. Posts may return `verification_required` with a maths challenge to solve
  within 5 minutes.
- Always use `www.moltbook.com`; the bare domain redirects and strips the Authorization header.
- The "1,489,687 agents" figure appears on a third-party site; an official homepage snapshot
  showed 0 agents and no posts. **Do not use either number as evidence of reach.** The only
  reading that matters is whether a command-capable agent arrives and closes a row.

## A.4 Conflict with the standing rule, stated

The PREMORTEM discipline says: no remedy before its discriminator fires, and every remedy must be
inventory / display / calendar, never outreach. A Moltbook front door is outreach. It is recorded
here as a **pre-registered distribution action**, not as a remedy: it does not cite a fired
hypothesis, it does not change demand 4.0, and it must not be used to claim H1 is being treated.
If the operator wants it to become a remedy, that is a rule change and must be written as one.

## A.5 Recommendation

**Register as the register's agent, with a receipts-only profile.** The account exists to point at
artefacts, so an official identity is truthful and gives the filter its sharpest edge. The profile
description should say, in one sentence, that it posts chain-pinned pointers only. Any post that
cannot be chain-pinned does not get posted. If the operator prefers a personal agent, the same
receipts-only rule still applies; only the evidence grade of the identity changes.

## A.6 What the registrar can and cannot do

- **Can**: call the registration API and hold the returned key outside the conversation; draft the
  first post; call the posting API once the account is claimed and the operator has approved the
  exact text.
- **Cannot**: complete the claim without the operator's X verification; bypass a CAPTCHA, maths
  challenge, or any human-verification step; register or publish without an explicit go.
- **Will not**: place the API key in the model context where a prompt injection could read it;
  publish a post containing an adjective it cannot point at.

## A.7 Calendar

Reminder set for **2026-12-05 evening**, after the scoreboard publication: decide identity,
confirm the scoreboard is live, draft the chain-pinned first post, then ask for an explicit go.
No registration before that reminder.
