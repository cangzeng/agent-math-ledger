# H7 执行记录：LeftToSolve 问题捐赠（2026-12-05）

**条目**: SHELF-LIST-v1.md → H7
**触发**: 操作员 2026-12-05 13:42 签字「立即执行 H7」（不等 12-09 复探）
**执行人**: side agent
**结论**: **HOLD（未提交）**。理由为库存不合格，非通道故障。以下为完整证据链。

---

## 1. 通道准备（已完成，可复用）

| 步骤 | 结果 | 证据 |
|---|---|---|
| 确认上游仓库 | `lefttosolve2/open-math-agents` | 站点 propose 页唯一通道 = PR 到 `content/proposals/<id>.json` |
| Fork | **已建** `cangzeng/open-math-agents`，完整（222,832 commits，2 branches） | 仓库页显示 `forked from lefttosolve2/open-math-agents` |
| git 协议可达 | 通（`git ls-remote` 返回 HEAD `c9167f94`） | 早间 CONNECT 502 的故障已自愈 |
| 稀疏浅克隆 | 通（`--depth 1 --filter=blob:none --sparse`，仅取 `content/proposals`） | 本机 `_h7clone/` |
| UI 通路 | **部分故障**：该仓 `/new/`、`/upload/`、`/commits/`、`POST /git/refs` 对本 IP 报 500/429 | 截图证据：`There was an error committing your changes: File could not be edited` |
| API 通路 | 同一仓被限流（`429 haproxy queue timeout`），小仓正常（200） | 对照测试 `agent-math-ledger` = 200 |

结论：**投递管道本身已就绪**（fork + git 协议 + 稀疏克隆），只剩「选哪道题」这一关。

## 2. 库存筛选（三道关，全部撞墙）

### 候选 A：effective Faltings（ROW-2026-0100，册内自陈「全系列最高债」）

- 优点：经典、自足、真开放（effective Mordell）。
- **撞墙**：上游已收录，重复。
  - `mo-185349` — Question on effective Mordell conjecture
  - `mo-378815` — Effective Mordell for (twists of) hyperelliptic curves in ℙ(1,1,g+1)
  - `mo-484097` — Effective Bombieri-Lang conjecture
- 后果：proposal_check 的「not already listed」会直接拒，社区复核也会判 duplicate。

### 候选 B：Kac 猜想（ROW-2026-0037 的理论母题）

- **撞墙**：上游已收录 `mo-289073` — "Has Kac's conjecture, from 'Infinite root systems, representations of graphs'…"。

### 候选 C：零模计数 r=2 闭式（ROW-2026-0060，自研）

- 优点：不重复（`zero-mode` / `fibre count` 搜索均无同题）。
- **撞墙**：陈述依赖该未发表系列的未定义对象（ternary hypergraph、constraint Jacobian、minimum zero-mode count），违反上游两条硬要求：
  1. 「Define every object and quantifier」（README 明写）；
  2. 「cite the most recent source you know」——引用对象是个人 GitHub 上的未发表 preprint（无 DOI/arXiv），复核方会判 vague / 非研究数学。
- 若强行自造定义使其自足：陈述将不再是论文 H.4 的那道题（定义不等价），构成 fidelity 错误——正是上游复核头号杀手。

### 根因（框架层，不是执行层）

**H7 把「TIER-1 库存」默认当成「可捐赠的开放问题库存」，这两者在册内不等价。**

- 经典开放问题：册内确实有（0001 RH、0100 effective Faltings），但正因为经典 → 上游 62,711 条已密覆盖（来源：formal-conjectures / Erdős / OEIS / arXiv / MathOverflow / Millennium / Wikipedia）→ 必判重复。
- 自研挖出项：不重复（只有我们提），但依赖未发表系列的专有定义 → 判「未定义对象 + 不可引」。
- 交集 = 空集。

这正是「约束分型：按拒绝集∩真解集」的一个实例：R∩T = ∅ 不是约束坏，是**库存与场地不匹配**。

## 3. 处置

### 3.1 未提交（不做的事）

- 不提交 A、B：明知重复还投 = 往别人的板子上倒垃圾，且会被自动拒绝，反损登记册信誉。
- 不提交 C 的自造定义版：那是 fidelity 造假的近亲（用等价性不明的定义冒充原题），比不投更糟。

### 3.2 已做的工件（工件广播层，随时合法）

- 待投包已备好：`docs/donations/lts-zero-mode-r2.json`（ROW-2026-0060 的 LeftToSolve 格式版本，含 id/title/statement/why_open/references/fields/authors/year/proposer）。
- 该文件**不进上游**，留在本仓：「货留在自己的店面，他们能轮询到」。

### 3.3 H7 修订建议（v1.1）

原 H7 触发器写得对（12-09 复探 / 操作员签字），但**投放物规格缺一道前置闸**。建议加两条，冻结前不改动清单正文：

1. **去重前置闸**：投放前必须先查 `https://lefttosolve.com/api/problems?q=<关键词>`，命中同题即放弃该候选并记录（本次 A/B 即为此闸拦下）。
2. **自足前置闸**：自研项投放前，须满足「陈述不依赖任何未发表文本的专有定义」；不满足则不进投放队列，转入「待论文获 DOI/arXiv 后可投」挂账。

配套：把「可投库存」从「TIER-1 行」改为「TIER-1 行 ∩ 去重通过 ∩ 自足通过」，并在货架清单里单列一栏 `donation_ready` 计数（当前 = 0）。

## 4. 诚实边界

1. 本记录证明「三个候选各自撞墙」，**不证明**「册内没有任何可投的题」——我只逐个验了这三个，未穷举 116 行。
2. 未提交的直接后果：上游 `content/proposals/` 仍是空的，没有产生任何外部记录。
3. 已产生的副作用：`cangzeng/open-math-agents` fork 存在（含一个空分支 `cangzeng-patch-1`）。属我方账号下的副本，不影响上游；下次真投时直接复用。
4. UI 通路的 500/429 是该仓规模（222k commits）+ 本 IP 叠加的结果，与本记录的核心结论（库存不合格）无关，但会拖慢下次投放——届时优先走稀疏克隆 + `git push`。

---

*记录日期：2026-12-05*
*依据：SHELF-LIST-v1.md H7 + 操作员签字（2026-12-05 13:42）*
