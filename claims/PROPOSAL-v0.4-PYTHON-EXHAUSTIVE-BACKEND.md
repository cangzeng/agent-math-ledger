# 提案：v0.4 第一件 —— 登记「Python exhaustive（显式有限图穷举）」后端

**提案编号**: PROP-v0.4-exhaustive-backend-2026-12-05
**状态**: 候选件（draft，未生效；排进 **2026-12-12 v0.4 窗口第一件**，与修正案同窗评审）
**作者**: registrar（agent 起草，cangzeng 终审确认方向）
**日期**: 2026-12-05
**前置约束**: **不动 v0.3 / Art.18.2 表一个字符**。在 12-12 投票通过前，本提案不得被引用为已登记后端，0130/0131 继续 `SUSPENDED`、`d_deficit=1`。

---

## 0. 一句话

把「显式有限图上的穷举验证器」登记为一个**作用域极窄**的后端 niche（`n_supplied` 只针对有限图枚举内容类），使 0130/0131 的机算收据取得 Art.18.3 所需的后端供给资格；不把它推广为通用 Python 证明后端。

## 1. 供给证据（已落链，非声明）

| 证物 | 锚 |
|---|---|
| 单 commit | `96213455cd174251ee495e023d687b397b662ecd`（12 文件，+1045/−2） |
| 验证器 blob | `factory/list_coloring_verifier.py` → `0b13f3013224ea19d4b7ddcb5bfe7fdc8c1eea87`（12,817 B） |
| 源比对器 blob | `factory/source_graph_bytes_check.py` → `51f3c3939300d1ca9e7bca640a2336097507f849`（3,404 B） |
| 机算收据 | `docs/REFUTATION-WAVE-COMPUTATIONAL-RECEIPT.md` → `20d503dc9f6743929d470534b93404241dc8ebbb`（5,337 B） |
| 正常态 | `ALL_OK exit 0`：0131 max=9；0130 源 4-list 无 4-total-colouring；两条独立实现一致 |
| 注毒态 | `FUZZ CAUGHT exit 1`：6 条跨边列表放宽到 5 色后 4-染色出现 |
| 逐字节锚点 | 16/16 `BYTE_CHECK PASS`；partial/total 源文本 sha256 与 canonical graph sha 已钉 |
| 远端闸 | 28/28 `ALL_OK`，双实现 head 相等；注毒 CAUGHT |

## 2. 申请登记的 scope（钉死，不许外推）

- **backend name**: `Python exhaustive (explicit finite graph enumeration)`；niche = `computation/finite-enumeration`。
- **n_supplied 主张范围**：仅限「输入图与列表由源文本显式给出、状态空间有限、可在精确算术下穷举」的内容类；对本批两行即 `n_required=1` 的有限图枚举。
- **明确不在 scope**：连续/无限对象、一般定理证明、未给显式图表示的构造、依赖浮点或启发式搜索的结果、I-/U- 类证书内容。
- **Art.19 投影免责**：这是有限图枚举的 0-path 可判内容，不外推为对原始数学陈述全谱系的审计；`χ''_ℓ≤5` 的上界仍来自源文献 [7, Thm 3.1]，本后端只证「给定 4-list 无 4-染色」。

## 3. 反驳形（预注册）

「在已钉死的 canonical 图输入上，验证器漏掉一个合法 4-total-colouring，或在注毒态没有找到本应出现的 4-染色，或两条独立实现给出不同判定」——任一成立即本后端条目回落，0130/0131 自动回 `SUSPENDED`，不漂白。

## 4. 通过后的机械动作（不提前做）

1. Art.18.2 增列本后端及 `n_supplied=1`（限上述 scope），按 18.4 走 revision proposal 流程，留修订记录。
2. 0130/0131 各自 `proposition_registration.backend_declaration.n_supplied` 1、`d_deficit` 0；`backend` 从 GAP 4 换成本后端或并列声明（GAP 仍未装，不得写"GAP 已供"）。
3. 走修复链翻 `EXT-REFUTATION-VERIFIED`，`closure_actor: cangzeng-side-machine`，ADJ-2026-001 登记员侧复算类；history 记 `state_transition`，证书附验证器 blob sha 与收据 sha。
4. 复跑 checker v0.3 隔离验证与远端闸；新 commit 单列，不混进 12-05 批。

## 5. 边界

- 12-12 前本文件是**库存**，不是判词、不是已登记后端、不构成 closure。
- GAP 4.13 本机未装的事实不因本提案消失；若 12-12 前有 GAP 机器可用，GAP 重跑同一 canonical 图（§1 两个 sha 钉死输入）仍可走另一条供给路径。
