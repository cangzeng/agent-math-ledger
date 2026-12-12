# vacuity_check.py — 前提有没有被真的消费

Poison case 测的是"期望值写错了"。这个门测的是"前提根本没被用"。两者是补集，
不可互替：一个不看输入、永远打印期望串的 checker，能通过我们所有的 poison 测试。

## 两级

| 级 | 机制 | 抓什么 |
|---|---|---|
| **L1 touch** | 在子进程里挂 `open` / `os.open` 审计，记录 checker 打开过哪些文件 | 根本没读输入 |
| **L2 bite** | 变异前提（JSON 里第一个数值 +1），重跑，stdout sha256 必须变 | 读了但结论与之无关 |

## 三个边界，写死在这里

1. **没有声明前提的卡，本门不适用。** 纯计算题（如 `exhaustive_total_coloring.py 30`）
   没有前提文件，门打印 `SKIP` 并退出 0。它不会为了跑而发明一个前提。
2. **baseline 已经是红的，不判。** 打印 `INCONCLUSIVE` 并退出 0。红的跑法不能用来判空虚，
   先修红。
3. **L2 只对证明器有意义。** schema 校验器（`check_register*.py`）的输出是"通过/不通过"，
   不是证书；它的退出码不因某个字段的数值变化而变，是职责如此，不是空虚。
   对校验器用 `--touch-only`，只跑 L1。

## 自测（4 例）

```
python tools/vacuity_check.py --self-test
SELFTEST PASSED: good consumed, bad vacuous, empty premise skipped, premise restored byte-identical
```

四例分别是：读且用（判 CONSUMED）、不读（判 VACUOUS L1）、无前提（判 SKIP）、
变异后前提字节恢复（防工具自己污染仓库）。

## 2026-12-12 第一次真跑，抓到一个真样本

```
python tools/vacuity_check.py --checker checker/exhaustive_total_coloring.py \
       --premise rows/ROW-2026-0130.json --touch-only -- 30
→ VACUOUS (L1): premise never opened by the checker
  baseline exit=0
```

读法要准：**这不是诈骗。** 那个 checker 通过 exit 0，它确实算出了见证。但它**从未打开行文件**——
20 顶点三次图是硬编码在脚本里的，行里的命题文字是另一份。

所以这条真读数是：**前提存在两份，一份在文字里，一份在脚本里，两者没有任何数据绑定。**
改行文不会影响 checker，改脚本不会影响行文。

这不是"零成本伪造闭合"，但它是"前提未登记为数据"。修法不是加门，是把图从脚本硬编码
提到行的可读字段，让 checker 从行读——那就是篇 0A 里 L 分量（下界证书 + 前提表）落地的地方。

## 与 CI 的位置

`vacuity_check` 应该和 `provenance_selftest` 并列，而不是替代它：
前者管"前提被用了吗"，后者管"期望值有出处吗"。两条都过，才谈得上"这个闭合有内容"。
