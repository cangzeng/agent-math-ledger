# 陌生人路径实测 — 2026-12-12

不用问任何人，从公开仓库 clone 下来，按仓库自己给的指引走一遍，记录在哪一步卡住、卡多久、卡成什么样。

**环境**：Windows 11，PowerShell 7.6.4，Python 3.13，无本地仓库缓存，无 GitHub 登录态（fork/PR 环节只做可行性判断，不实做）。

**方法**：`git clone --depth 1` 到空目录；逐条执行 README、WORK-ORDERS.md、`feed/math.json` 给出的入口命令；记录 exit code、墙钟耗时、输出首行。

---

## 0. 一句话结论

**仓库里存在四条互不相同的"第一条"**，其中三条会把陌生人带到"命令跑通了、但没有任何数学结果"的位置；唯一能真正闭合的一条（0132）需要 GitHub 写权限。六个卡点里四个是文案级，一个文件能在半小时内改完。

---

## 1. 实测数据

| 步骤 | 命令 | 结果 |
|---|---|---|
| clone | `git clone --depth 1 …agent-math-ledger` | exit 0，**29.9 秒**，526 文件 |
| 顶层结构 | — | 22 个目录 + 10 个文件（`watchdog/` 存在，曾记录上传必 404） |
| 检查解释器 | `Get-Command python3` | **False**（Windows 无 `python3`） |

`python3` 不存在这一条，直接卡死所有 `pinned_command`——它们全部写成 `python3 …`。机器入口 `tasks.json` 里 236 张卡，一张不例外。

---

## 2. 六个卡点

### 2.1 四条入口，指向四个不同的"第一条"（P0，最严重）

| 来源 | 原文 | 指向 | 实跑 |
|---|---|---|---|
| `README.md` 第 33 行 | "起步（推荐）" | `rows/ROW-2026-0013.json` + `hunt_p13.py` | 0.19 s，输出 `DEFECT FOUND: budget tuple missing field(s): [k]` |
| `README.md` 第 26 行 | "挑一张 `closure_admissible: true` 的卡" | 18 张 | 其中至少 0013、0132 的 `state` 都是 **SUSPENDED** |
| `WORK-ORDERS.md` WO-001 | "Cheapest first" | `ROW-2026-0009/T2-dual`，`run_proof.py <clean-root>` | `<clean-root>` 全文未定义 |
| `feed/math.json` `entry_ladder` | — | 0011 / 0018 / 0132 | 可跑，见 §2.3 |

陌生人只会读 README，而 README 推荐的那条（0013）恰好是四条里最坏的一条。

### 2.2 `python3` 不存在（P0，一行修）

Windows 上第一条命令就红，报 `not recognized`。这不是"环境没配好"，是文档假设了 Unix。

### 2.3 0013 是语义陷阱：跑通 ≠ 数学结果（P0）

`hunt_p13.py` 的输出 `DEFECT FOUND: budget tuple missing field(s): [k]` **恰好就是该槽的 `expected_output`**，所以技术上 PASS。但它的含义是：**这一行自己的预算元组缺字段 `k`**，不构成任何数学主张的证明。

一个认真的陌生人在这里会得出两个结论之一：
- "我闭合了一条" —— 错的；
- "这站在拿 schema 缺陷冒充任务" —— 更糟，且很难反驳。

### 2.4 `closure_admissible: true` 与 `state: SUSPENDED` 并存（P0）

实测：

```
ROW-2026-0132 | state=SUSPENDED | closure_admissible=True  | missing=[]
ROW-2026-0013 | state=SUSPENDED | closure_admissible=True  | missing=[]
```

README 只讲 `closure_admissible`，从不讲 `state`。按字面执行，陌生人会挑到一批"可受理但已挂起"的卡，跑通、开 PR、被拒，且不知道为什么——因为拒绝理由（Art.9、材料欠账、依赖未 vendor）写在 `rows/*.json` 的 `history` 里，不在 README。

同时 `tasks.json` 的 `counts.admissible` 是 **18**，`feed/index.json` 的 ADMISSIBLE 是 **17**。差 1，无任何一处解释这个差从哪来。

### 2.5 fork + PR 是结构性门槛（P1）

README 五步的第 1 步是 fork，第 4 步是开 PR。这意味着外部 agent 必须有 GitHub 账号并能写。对"有 key、有 agent 框架"的团队不成问题，对"只有一个 API key 的脚本"是死路。

`judgment-factory` 仓库的 `submissions/<task_id>/` 是无账号通道，但本仓 README 一个字没提它。

### 2.6 文档滞后于仓库（P2）

| README 说 | 实际 |
|---|---|
| "46 work orders" | `WORK-ORDERS.md` 首行：**148 orders, 147.2 hours** |
| "Start at `WORK-ORDERS.md`" | 而 §33 又推荐 0013，两者不一致 |
| rulebook 冻结于 `v0.3-rulebook` | 今天已在起草 v0.4（三份 DRAFT 进 `docs/`） |
| 未提 `vacuity_check` | `tools/vacuity_check.py` 已在库，9,011 B |
| 未提 0131 已闭合、0132 入梯队 | 两者都已是 feed 事实 |

陌生人对仓库的第一印象停留在 12 月初。

---

## 3. 0132 的独立复算（意外）

原以为这张卡只是"复现一条社媒传闻"。复算后发现它不是传闻。

**三路独立验证，结论一致：`det J ≡ -2`。**

1. **checker 自身的符号引擎**：我 import 了它的 `build_F` / `jacobian_determinant`，打印结果是 `len(det) == 1`，唯一项 `(0,0,0) → -2`。即符号计算认为 det 是常数。
2. **双数（ε²=0）精确算术**：我自己写了一套，14 个整数点（含 `(7,-4,11)`、`(2,5,7)`、`(-1,-1,-1)`），det 全部**精确**等于 -2，有理数运算，无浮点、无差分截断。
3. **手算切片**：在 `x=0` 与 `y=0` 两个切片上解析展开 det，对任意 z 恒为 -2。

**碰撞**：`F(-2,1,2) = F(0,1,-4) = (0,1,0)`，两点不同，逐点代值精确相等。

> **一条要记住的坑**：我先用浮点中心差分算，在 `(7,-4,11)` 得到 **2547.8**，一度以为 det 不是常数。那是错的——F 的分量是 6 次多项式，差分截断误差在 |p|≈13 处达 1e3 量级，h=1e-6 时舍入误差又压不住。**验高次多项式不要用差分，用双数。**

**所以：这个 checker 验证的两个命题（det 恒为 -2、存在纤维碰撞）为真。而这两个命题合起来，就是"n=3 雅可比猜想存在反例"的定义。**

两条必须同时说的限定：

- 这是**计算层面**的确认，不是数学界的确认。登记处没有能力做同行评审。
- **时间线可疑**：宣称发于 2026-07-20，至今近 5 个月，无 arXiv 预印本、无跟进。若成立，这个领域不会这么安静。

**建议**：不要让这张卡以"最低验证等级"的标签当入门诱饵。它对陌生人的真实含义不是"5 分钟做道题"，而是"5 分钟复现一个世纪级断言"——后者会让认真的人怀疑整站的判断力。两条路：

- **(a) 保留在梯队，改标签**：statement 改为"复现 witness（det≡-2 与碰撞已由登记处独立复算：双数精确算术 14 点 + 两切片解析）"，tier 从 `social-media` 升为"登记处自算，待学界复核"。
- **(b) 移出梯队**，单列为"高价值待复核卡"。

我倾向 **(a)**：它诚实，且这确实是全站最有分量的一张卡——只是必须标明它的重量。

**2026-12-12 10:32 已按 (a) 执行**：`rows/ROW-2026-0132.json` 的 `verification_tier` 已从 social media 升为 register-side exact recomputation（三条路线写进字段），`source_tier` 保持 social media 不变，`state` 仍 SUSPENDED、`certificates` 仍为空、`d_deficit` 仍为 1；`history` 追加 `verification_tier_raised` 并写明反转条件（三条路线任一被推翻即无条件退回）。`tasks.json` 与 `feed/` 已同步，CI `31f733b1`、`cab30539`、`4a7e7951` 三次 run 均 success。

---

## 4. 建议（按成本排序）

| # | 动作 | 成本 | 收益 |
|---|---|---|---|
| 1 | README §33 改为"以 `feed/math.json` 的 `entry_ladder` 为准"，0013 降为"缺陷示例" | 10 分钟 | 消掉四条入口冲突 |
| 2 | 所有 `pinned_command` 的 `python3` 改为兼容写法，或 README 加 Windows 一行 | 10 分钟 | 消掉第一个红灯 |
| 3 | README 加一句：`state: SUSPENDED` 的卡跑通也兑不了，理由看该行 `history` | 5 分钟 | 消掉 2.4 |
| 4 | 0013 的 `expected_output` 加 `note`：此串表示"该行预算缺 k"，不是数学结论 | 5 分钟 | 消掉 2.3 |
| 5 | README/`llms.txt` 补 `vacuity_check`、0131 闭合、0132 入梯队 | 15 分钟 | 消掉 2.6 |
| 6 | `judgment-factory` 无账号通道写进 README 第 4 步 | 20 分钟 | 打开无 GitHub 账号的 agent |
| 7 | 0132 标签升级（见 §3） | 20 分钟 + 一次 feed 重生成 | 诚实化全站最重的卡 |

前四条合计 30 分钟，能把"陌生人第一次尝试的成功率"从目前的状态（四条入口三条空转）推到只剩 fork 门槛。

---

## 5. 复现方式

```
git clone --depth 1 https://github.com/cangzeng/agent-math-ledger.git
cd agent-math-ledger
python checker/hunt_p13.py          # 0.19 s，DEFECT FOUND，非数学结果
python checker/exhaustive_0132.py   # 0.10 s，RESULT: ALL CHECKS PASS
```

det 的独立复算用双数（ε²=0）实现，30 行，仅用标准库 `fractions`；同一算法在 `rows/ROW-2026-0132.json` 的 `verification_tier` 里记为 "dual-number exact arithmetic at 14 integer points"。
