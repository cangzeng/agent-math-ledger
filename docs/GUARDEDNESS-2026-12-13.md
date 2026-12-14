# GUARDEDNESS 2026-12-13 — 安全属性机器守卫清单（人读摘要）

机读真源：`data/machine-guardedness.json`（21 行）。审计器：`tools/guardedness_audit.py`（S0–S4）。被审对象：`cangzeng/agent-math-ledger`。工作区 `git status --porcelain` 0 行。

## 读数（截至 2026-12-14，第三轮：写入唯一性入册）

**21 行、扣 2 条 policy 后 19 行进分母：已建成 18/19 = 94.7%，当下跑绿 18/19 = 94.7%，残余 1/19 = 5.3%。**

残余只剩一条：全局语义对应（篇13 定理 6.2，meager 集，无有限机器判据）。

| 层 | machine | machine-red | human | absent | policy | 合计 |
|---|---|---|---|---|---|---|
| 散列 | 2 | 0 | 0 | 0 | 0 | 2 |
| 编码 | 4 | 0 | 1 | 0 | 0 | 5 |
| 自举 | 3 | 0 | 0 | 0 | 0 | 3 |
| 制度 | 4 | 0 | 0 | 0 | 0 | 4 |
| 密钥 | 5 | 0 | 0 | 0 | 2 | 7 |
| **合计** | **18** | **0** | **1** | **0** | **2** | **21** |

## 本轮新建的两件（absent 清零）

**`tools/env_drift_check.py`（自举层）**：每份 run-proof 收据带 `env_digest`（python 版本 + 实现 + 平台串 + numpy/sympy/scipy 版本，sha256 前 16 位）；探针按 `task_id` 分组比对，同一任务出现两个指纹即 `FLAG`，缺指纹记 `uninstrumented`，不算漂移。自测 **3/3 PASS**。实扫 **43 份收据 instrumented=0**——`run_proof.py` 已加字段，下一次跑才带上；**旧收据不补造**，这是纪律不是惰性。

**`tools/registrar_presence.py`（制度层）**：`git log -1 --format=%cI` 数空闲天数，超 `--max-idle-days`（默认 30）就把 `registrar_status: lapsed` 写进状态文件。自测 **2/2 PASS**：现场 idle **0.01 天 present**，拨钟 +40 天 **lapsed**。`--as-of` 做反事实，不碰真实时钟。

## 写入唯一性（2026-12-14 新入册，TS-inst-04）

`tools/guard_dupe.py`：写入前先问"远端是不是已经就是这份内容"。文件通道比 `hash-object --no-filters` 与 `HEAD:<path>`；评论通道按 `created_at` 取线程最新（GitHub 对 issue comments 忽略 `sort`/`direction`，`per_page=1` 拿到的是最旧那条）再比 sha256。自测 **7/7 PASS**（离线部分；评论通道四态人工验过）。

它与 `TS-hash-01` 是同一病灶的两个症状：web 写通道静默失败，既能让工作副本的字节悄悄偏离 blob（CRLF 假红），也能让"重试"变成重复提交的许可证。前者守写入之后（摘要 == 字节），本条守写入之前（目标 == 内容）。

## CI 接线

`backend-gate.yml` 从 10 步扩到 **18 步**，新增六步：

- `Guardedness registry audit`（**阻断**）——审计清单本身，不审门；
- `Registrar presence`（信息性）——lapsed 是要发布的事实，不是构建失败；
- `Environment drift`（信息性）——待收据全面带指纹后转阻断；
- `Poison test for the two new instruments`（**阻断**）——两个新探针必须自己能失败；
- `Write-uniqueness guard self-test`（**阻断**）——重复写入的判据必须自己能拦；
- `Supply meter`（信息性，永不作目标）——一行打印 `rows_on_table / strict–weak–debt / feeds_present`，让弱来源率像体温计一样每次可见。

`paths` 补了 `tools/**`、`data/**`，否则改工具不会触发这条流水线。

## 两道红门：已结（成因是换行符，不是数据）

2026-12-13 晚读数（快照）：`tools/provenance_selftest.py` exit 1，11 子用例 8 过 3 红，三张卡（0193/0194/0195）的 `sha256_evidence` 与 checker 磁盘字节不符。

2026-12-14 实测：**登记值从未错过**。`git show HEAD:` 的 blob 字节是 LF，其 sha256 恰等于登记 evidence（`8c9b8a89…` / `7038c58d…` / `e3301198…`），自 2026-12-12 首次导入起未变；不符的是**本机工作副本被 CRLF 化**——系统级 gitconfig `core.autocrlf=true`、仓库级 `false`，git 比对做归一化，所以 `git status` 干净而磁盘字节已经不同。

处置：三份 checker 归一为 LF（不改一个字节的语义内容），两门转绿：`SELFTEST OK 11/11`、`PROBLEMS 0`。**没有重签，也不该重签**——重签会把正确的登记值改成迎合错误的磁盘状态。判据三条并列：`git hash-object --no-filters` vs `rev-parse HEAD:<path>`、行内 evidence vs 磁盘 sha256、`git status`（只能当参考）。

## 残余（1 条，定理级理由）

| id | 属性 | 理由 |
|---|---|---|
| TS-enc-05 | 全局语义对应 | 全局语义保持是 meager 集（篇13 定理 6.2），不存在有限机器判据；由语法层（Lean 编译）+ 局部层（TS-enc-01/02）+ 人工登记三层覆盖 |

## 两条 policy（不进分母）

- `TS-key-06 身份绑定密钥不做阈值化`：设计禁令，不是待办。
- `TS-key-07 签名算法 PQC 迁移`：guard=`trigger`，三条触发条件任一成真才施工（NIST 过渡时间表更新 / 整数分解或离散对数被量子机实际完成 / Base 链 PQC 迁移启动）。

审计器对 policy 行强制要求 `rule` + `enforcement`，缺一即 FAIL S4，防止把禁令伪装成机器守卫。

## 审计器用法

```
python tools/guardedness_audit.py --root .                    # 结构审计（本轮 PASS, exit 0）
python tools/guardedness_audit.py --root . --strict           # 红门即失败（本轮 exit 0）
python tools/guardedness_audit.py --root . --prev <上季快照>    # 加单调性 S3
```

S1 抓"清单写了个不存在的守卫"；S2 抓"human 当懒惰档"；S3 抓"清单悄悄缩水"；S4 抓"禁令伪装成守卫"。

**S2 在首轮就抓到清单自身的分类错误**：`TS-key-06` 原写 `human` + 语义理由，被判红；改判 `policy` 后正确。清单类工件的腐化确实发生在第一天。
