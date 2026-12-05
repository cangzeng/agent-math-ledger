# REFUTATION-WAVE-COMPUTATIONAL-RECEIPT.md — 0130/0131 机算复算收据

> 时刻：2026-12-05 16:25–16:40 CST。执行人：cangzeng-side-machine（本登记处侧机）。
> 性质：**负信息收据 + L2 复算证据，不是 closure certificate**。两行状态保持 `SUSPENDED`，理由见 §4。

## 1. 后端实况（诚实边界）

- 任务书要求 GAP 4.13 首装。本机 `which gap` → command not found；`winget search GAP --exact` 与
  `winget search "GAP system computational discrete algebra"` 均返回「找不到与输入条件匹配的程序包」。
  机器上没有 choco / scoop / conda / mamba / pacman / apt 可用。
- 因此**没有安装 GAP**，也没有以 GAP 名义出具任何结果。下面全部是 Python 3.13.14 的精确穷举，
  按源 §2 的显式构造逐元素枚举，属**等价验证路径**，不是 GAP 后端供给。
- 论文给出的 `χ''_ℓ ≤ 5` 依赖文献 [7, Theorem 3.1] 的引用；本收据只机证「源 4-list 分配无 4-total-colouring」，
  不独立机证该上界。

## 2. 双态 fuzz（正常必过 / 扰动必拒）

命令：

```
python factory/list_coloring_verifier.py            # 正常态
python factory/list_coloring_verifier.py --poison-graph   # 注毒态：6 条跨边列表从 4 色放宽到 5 色
```

正常态输出（exit 0）：

```
PARTIAL_VERTICES 14 EDGES 28 TRIS_DISJOINT True
PARTIAL_MAX_COLOURED 9 SOURCE_CLAIM 9 MATCH True
TOTAL_VERTICES 20 EDGES 30 CUBIC_SIMPLE True
TOTAL_4_COLOURING_VALID True
LEMMA_2_1_EXHAUSTIVE True PROPER_COLOURINGS 48
LIST_TOTAL_4_COLOURING_EXISTS False WITNESS None
STRUCTURAL_PROOF_WITNESS False None AGREES True
ALL_OK exit 0
```

注毒态输出（exit 1，CAUGHT）：

```
LIST_TOTAL_4_COLOURING_EXISTS True WITNESS {1: 2, 2: 1, 3: 1, 4: 1}
STRUCTURAL_PROOF_WITNESS True {1: 2, 2: 1, 3: 1, 4: 1} AGREES True
FUZZ CAUGHT exit 1
```

两条独立实现：① 逐块枚举内部 11 元素可达的 `{v, e_a, e_b}` 三元组，再逐跨边判定；
② 直接按源证明的 `S_i={i,s_i}` 交集论证。二者在正常态与注毒态均一致。

## 3. 输入图与源逐字节核对

```
python factory/source_graph_bytes_check.py ../_partial_list.txt ../_total_list.txt
```

```
PARTIAL_SOURCE_SHA256 c4fc6e60d8e1a900cfacb8246c42ae841a4b422449a975a4f207afd07fc4a60c BYTES 8025
TOTAL_SOURCE_SHA256  cd54f2fe6b9372982f39732f13db462e471d37d325ab2e0de5c4c44109f8b2b0 BYTES 14902
SOURCE_ANCHORS 16 MISSING 0
PARTIAL CANONICAL_BYTES 490 CANONICAL_SHA256 213bd35f8cc27b67b3d96b110519fec0103577d3a05b48a130024b1f9eaa1026
TOTAL  CANONICAL_BYTES 438 CANONICAL_SHA256 1f3cb803f0a9628088951d3b141b3c939d478770953acbf26d0e3e016330979a
BYTE_CHECK PASS exit 0
```

16 条锚点逐字取自 PDF 提取文本（§2 的三角形/terminal/列表句与 K₂,₃/跨边/列表句），
规范化仅合并 PDF 软连字符与硬换行，不改字符。PDF 提取文本本身是临时文件，未推 main；
上面两个 sha256 是本次比对的输入钉子，可复跑重建。

## 4. 为什么不翻 VERIFIED（硬闸优先于任务书期待）

- `docs/RULEBOOK-AMENDMENT-BACKEND-FAITHFULNESS.md` Art.18.2 的作用域表 v0.1 **没有 GAP 条目**；
  两行 `backend_declaration` 写的是 `n_required=1, n_supplied=0, d_deficit=1`。
- Art.18.3：`closure ACCEPTED iff n_required <= n_supplied`，此处 `1 <= 0` 为假 ⇒ merge time 必拒。
- Art.18.4：作用域表只能通过 revision proposal 改动，登记处不得静默改表放行。
- 任务书说「通过则翻 VERIFIED」，但「通过」在册内的定义包含后端供给；本机 GAP 未装、表未升格，
  故**机算 PASS ≠ closure 通过**。机器结果记为 L2 复算与负信息收据，状态保持 `SUSPENDED`。
- 下一步（需走规则流程，不在本批自动执行）：向 Art.18.2 提交 revision proposal，
  申请登记「Python exhaustive（explicit finite graph enumeration）」后端及其 n_supplied；
  或在能装 GAP 4.13 的机器上以 GAP 重跑同一 canonical 图（§3 两个 sha 钉死输入）。

## 5. 本轮修掉的验证器错误（登记，不掩盖）

1. **三角形顶点组重叠**：初版 `T_i=(2i,2i+1,2i+2)` 使相邻三角形共享顶点，违反源文 "pairwise disjoint"；
   改为 `(3i,3i+1,3i+2)` 后 12 个三角顶点互不相交。
2. **4-total-colouring 中 a/b 边同色**：初版把 `v a_i` 与 `v b_i` 都染 `follow(c)`，同一顶点两条边同色，
   本身就不是合法 total colouring；改为源文的 follow / precede 分色，并补上 edge/edge 冲突检查。
3. **跨边颜色未避开端点两条边**：穷举把 v 的颜色、两条内部边颜色分开判，漏掉跨边与两条内部边相 incident；
   改为枚举可达三元组 `{v, e_a, e_b}`，跨边色必须避开全部三色。
4. **跨边列表的循环下标算错**：`(1,4)` 是 `B_4 -> B_1`，应 omit `cyc(4+2)=2`，初版按 `i=1` 算成 omit 3；
   修正后正常态由「假存在 4-染色」变为正确无解。
5. **Lemma 2.1 复现写错**：初版把 a/b 处可用色误当成 `palette - {a,v1,v2,v3}`；
   改为枚举两组边色的排列并逐项验端点与 incident 冲突，得 48 个合法 4-染色，全部满足 `c(a)=c(b)`。

以上每一条都是「本地看起来对、独立核对发现错」的实例；不作口头承诺，代码即修复。
