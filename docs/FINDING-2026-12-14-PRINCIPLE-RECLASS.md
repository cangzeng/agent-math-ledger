# FINDING 2026-12-14 — 原理性悬置：三码落地与 77 张卡的复核读数

**结论先说：77 张 NO_DEFINITION 里，本次复核判定为 principle 的是 0 张。**
三码落地了，但没有一张卡被重新分类。这不是没做，这是做出来的读数。

## 1. 为什么需要三个新码

现有六个残差码都是**工程欠账形态**，每个都带一个可执行动作：

| 码 | remedy |
|---|---|
| NO_HARNESS | 按 0128/0024 模板建 spec + verify |
| NO_DATA | 入库 + 钉 sha256 |
| NO_DEFINITION | 登记处亲手写清复算什么、容差多少 |
| TRANSPORT | 钉 tag、vendored 依赖 |
| DERIVED_DRAFT | 补 pinned command 后 ratify |
| J_LAYER | 保持移出任务面 |

六码里没有一档能表达"这个定义在这套规则里根本写不出来"。于是原理性边界只能塞进 NO_DEFINITION，
而 NO_DEFINITION 的语义是"还没写清"——一个**排期**语义。RULEBOOK Art.19 第 3 条禁止把原理性边界
当作临时工程限制，塞进 NO_DEFINITION 恰好踩线。

## 2. 落地了什么

- `registry/residue-taxonomy.json` 增三码：`NO_DECIDER`（判定程序不存在）、`NO_META_RESOURCE`
  （需要超出该系统证明力的资源）、`NO_EXPRESSION`（系统内不可定义）。三码带 `class: "principle"`、
  `remedy: null`、`owner: "none"`、`fix_kind: "none"`，另带 `witness` 指向 0C 的定理 6/7/8。
- 区分力只来自 `class` 与 `remedy` 两处：六码的 remedy 是动作，principle 码的 remedy 是 `null`。
  写成 principle 等于宣告"这不是排期问题"。
- `tools/residual_code.py`：`VALID` 集合加入三码；`PRINCIPLE` 集合单列；
  **机器不得自行推断 principle 码**——`classify_missing` 对"不可判定"的文本也返回 None。

## 3. 唯一入口：登记处逐条写依据

新文件 `registry/principle-residuals.json`（`overrides: []`，现为空）。
`tools/residual_code.py --audit` 在分类之后应用它，并 fail-closed 于四种情形：

| 情形 | 处置 |
|---|---|
| override 指向不存在的 card_id | 拒收（violation） |
| override 的 code 不是 principle 码 | 拒收——把工程欠账登记成 principle 等于宣布它永不修 |
| 没有 basis | 拒收 |
| principle 卡还带 remedy | 置为 null——写得出动作的就不是原理边界 |

为什么必须走一个注册表，而不是直接改 audit JSON：`data/admissibility-audit.json` 是
`tools/tier_audit.py` 的生成物，手改会在下次重生成时被抹掉。注册表是持久的，且可被复算。

## 4. 77 张卡的复核：方法与读数

方法：把 77 张 `residual_code == "NO_DEFINITION"` 的卡全部读出，按 `blocking` 原句归类（30 种不同原句），
逐条判它陈述的是"尚未取得"还是"不可能取得"。判据只要一条：

> principle 要求**不可能性的证明**（无判定程序 / 独立于系统 / 系统内不可定义），
> 而不是"还没有解"。开放问题不是不可判定问题。

读数：

| 原句类型 | 张数 | 判定 |
|---|---|---|
| `blocking` 为空 | 29 | 欠账（连阻塞理由都没写），不可能是原理边界 |
| "an open question mined from the corpus; no frozen command or verifier stands behind the obligation" | 20 | 欠账（缺命令/验证器） |
| "no artifact stands behind the obligation (……)" 各具体义务 | 28 | 欠账（每句都是一个可执行动作：转录常数、重算不变量、补编码方案……） |
| 其余 0 张自述不可能性 | — | — |

**0 张被判定为 principle。** 三个新码目前各 0 张。

## 5. 一个诱人的错误升级，记下来免得下次犯

77 张里有一张的阻塞原句是"给出 P=NP 或 P≠NP 的判决性证明证书"。看上去很适合塞进 NO_DECIDER，
因为"没人做出来"。但 P vs NP 是**开放问题**，不是**不可判定问题**：它有判定程序（枚举证明并检查），
只是资源不够。这正是 NO_META_RESOURCE 与"太难了"的分界线，也是 Art.19 第 3 条真正要防的事——
把"我们做不到"写成"原则上做不到"。所以它留在 NO_DEFINITION。

## 6. 第一处真实读数的意义

三码各 0 张，说明的是：**当前语料里没有原理边界被错记**，而不是"三码没用"。三码的作用是前瞻的——
下一次真出现一个不可判定的槽，登记处有一个诚实的格子可填，不必再把它写进"还没写清"。
按这套账本的规矩，一个能填写但没有被填的格子，价值在于它让第一次误填变得可指认。

## 7. 复核命令

    python tools/residual_code.py --self-test        # 13 例（10 文本 + 3 原理泄漏）
    python tools/residual_code.py --audit <copy>     # 在副本上跑，不要动生成物
    python checker/check_register_v03.py --rows rows --rulebook-tag "v0.3-rulebook@$(git rev-parse 'v0.3-rulebook^{commit}')"