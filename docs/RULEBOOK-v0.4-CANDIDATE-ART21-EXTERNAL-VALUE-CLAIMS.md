# RULEBOOK-v0.4 候选条款 — Art. 21 外部计价声称（预注册草案）

状态：**候选，未生效。** 落仓 ≠ 生效；v0.4 定稿时按条款号吸收，v0.1/v0.3 冻结文本零改动。
起草日 2026-12-14。缘起：外部计价单位声称与本账挂钩的情形。本条只写形状，不针对任何具体项目、发行方或币种。

## 21.0 术语隔离（先声明，否则后面全错）

本册已有的 `settlement_certificate_class`（Pi/U/Sigma）里的 settlement 指**数学闭合结算**，不是货币结算。
本条一律用 `external value claim`（EVC）指钱，禁止把 settlement 借去指钱：一个词被两个域共用，两个域的闸就会互相放行。

## 21.1 定义

An external value claim is any public statement that

(a) a unit of value issued outside this ledger is authorized by, backed by, settled by, or
    denomination-compatible with this ledger; or
(b) this ledger's receipt chain has approved such a unit.

声称 = (a) ∨ (b)。声称主体是谁不影响定义：第三方说、本册读者说、机器说，同为 EVC。

## 21.2 它有反驳形 —— 不是「未注册噪声」

EVC 的反驳形（counter-certificate）是**一次对本链的枚举**：

> 在 commit `<sha>` 上，`rows/**` 中不存在任何带授权字段的行。

授权字段是显式枚举，不是子串匹配（R1 硬约束：曾因 "S1" 子串判类把 5/10 只票方向做反）：

    authorizes_external_value, external_value_authorization,
    accepts_external_unit, backs_external_value, settles_external_value

- 存在这样一行 ⇒ 声称在该行、该单位上成立，且**只**在该行上成立（行号即授权凭证）。
- 不存在 ⇒ 声称在 `<sha>` 上被否证，带时间戳，可复核。

处置差别值得写清：把它当「未注册对象、不裁决」，等于给它最想要的东西——**没有判词**。
给它反驳形，它得到的是**带 sha 的否证**，而且这个否证是一行 `grep` 级的检查，代价 O(#rows)。
「不假、只是没形状」对骗子是赞美；「在 6180524 上不存在授权行」才是判决。

**硬规矩**：等价性证明由**链**给出，不得由声称方提交。声称方自带「我们可被字节级验证」的证书，
等于考生自己出卷——这与 C-3「先声明反驳通道形状，再声称内容」同型，反过来用就是作弊。

## 21.3 承认只走写路径

No acknowledgment of an external unit exists except as a signed row in `rows/`, past the merge gate,
`guard_dupe`, and the authorization table.

README 里写、论文里引用、公告里宣布、沉默不语、或者「没有否认」——都不是承认。
单向链接免费且无效果（谁都可以链我们，我们无法阻止，也不需要阻止）；
双向承认要签名（密钥在本册）。**币值主要来自后者**，所以闸只画在后者。

## 21.4 不受理的那一半（经济承诺）

If the claim also asserts price, floor, redemption, yield, or return of the external unit,
its residue sits at the world interface (layer 4) and is refused under the existing `R-temporal`
(JUDGMENT-FACTORY §1.2), disclosed as a refusal receipt.

不新增理由码。taxonomy v2 的旧码映射表是活的登记对象，扩码会让那张表失真；能用现码就用现码。

## 21.5 静默不是规则对象

本条不规定「要不要回应、要不要转载、要不要引战」。回应与否是策略，不是规范；
把它写进规则，等于让规则依赖第三方的行为（无界依赖）。
本条只规定一件可核验的事：**不得写出不存在的承认。**

## 21.6 禁线

1. 不得把任何具体外部计价单位、发行方、合约地址写进 `rows/`、`registry/`、`feed/`、`README`，
   包括作为「示例」。命名是承认的唯一合法形式就是一行；写在别处就是免费背书。
2. 不得引本条去评价任何具体项目（正面亦不行）。本条评价的是**形状**，不是对象。
3. 不得据本条建黑名单。黑名单也是名单，也走写路径，也是承认的镜像——封杀与背书共用同一支笔。

## 21.7 验收（预注册，机器可跑）

- `tools/external_value_claim.py --root .` 能给出带 `sha` 与 `sampled_at` 的两种回执之一：
  `NO-AUTHORIZING-ROW`（exit 0）或 `CLAIM-HOLDS`（exit 1，并列出行号）；不可答时 exit 2 / `UNMEASURED`，
  不得把「读不到」记成「没有」。
- 注毒反测（R5）：造一行带 `authorizes_external_value` 的假行，脚本必须翻成 `CLAIM-HOLDS`；
  若注毒后仍 `NO-AUTHORIZING-ROW`，该脚本是假绿，不算实现。
- 术语隔离可查：本文件内 `settlement` 不出现于 EVC 语义位置（grep 可验）。
- v0.1 / v0.3 字节零改动：起草前后 `git hash-object` 相等。

## 21.8 与 v0.3 的关系

本条**不修改**任何 v0.3 条款，只新增 Art. 21。若 v0.4 评审否决本条，v0.3 行为不变，
本条降为 `docs/` 下的历史文书，仍可被引用为「已预注册但未吸收」——与 §7 草案同一处置方式。
