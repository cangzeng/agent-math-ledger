# GUARDEDNESS 2026-12-13 — 安全属性机器守卫清单（人读摘要）

机读真源：`data/machine-guardedness.json`（19 行）。审计器：`tools/guardedness_audit.py`（S0–S4）。被审对象：`cangzeng/agent-math-ledger`。工作区 `git status --porcelain` 0 行。

## 读数（2026-12-14 第二轮，Phase 2 + CI 接线之后）

**19 行、扣 1 条 policy 后 18 行进分母：已建成 17/18 = 94.4%，当下跑绿 15/18 = 83.3%，残余 1/18 = 5.6%。**
残余只剩一条：全局语义对应（篇13 定理 6.2，meager 集，无有限机器判据）。
差的 11.1 个百分点是两道红门，见下。

| 层 | machine | machine-red | human | absent | policy | 合计 |
|---|---|---|---|---|---|---|
| 散列 | 1 | 1 | 0 | 0 | 0 | 2 |
| 编码 | 3 | 1 | 1 | 0 | 0 | 5 |
| 自举 | 3 | 0 | 0 | 0 | 0 | 3 |
| 制度 | 3 | 0 | 0 | 0 | 0 | 3 |
| 密钥 | 5 | 0 | 0 | 0 | 1 | 6 |
| **合计** | **15** | **2** | **1** | **0** | **1** | **19** |

## 本轮新建的两件（absent 清零）

**`tools/env_drift_check.py`（自举层）**：每份 run-proof 收据带 `env_digest`（python 版本 + 实现 + 平台串 + numpy/sympy/scipy 版本，sha256 前 16 位）；探针按 `task_id` 分组比对，同一任务出现两个指纹即 `FLAG`，缺指纹记 `uninstrumented`，不算漂移。自测 **3/3 PASS**。实扫 **43 份收据 instrumented=0**——`run_proof.py` 已加字段，下一次跑才带上；**旧收据不补造**，这是纪律不是惰性。

**`tools/registrar_presence.py`（制度层）**：`git log -1 --format=%cI` 数空闲天数，超 `--max-idle-days`（默认 30）就把 `registrar_status: lapsed` 写进状态文件。自测 **2/2 PASS**：现场 idle **0.01 天 present**，拨钟 +40 天 **lapsed**。`--as-of` 做反事实，不碰真实时钟。

## CI 接线

`backend-gate.yml` 从 10 步扩到 **16 步**，新增四步：

- `Guardedness registry audit`（**阻断**）——审计清单本身，不审门；
- `Registrar presence`（信息性）——lapsed 是要发布的事实，不是构建失败；
- `Environment drift`（信息性）——待收据全面带指纹后转阻断；
- `Poison test for the two new instruments`（**阻断**）——两个新探针必须自己能失败。

`paths` 补了 `tools/**`、`data/**`，否则改工具不会触发这条流水线。

## 两道红门（真读数，不是推测）

`tools/provenance_selftest.py` exit 1，11 子用例 8 过 3 红：

```
FAIL ROW-2026-0193/T1-recompute  sha256_evidence is not the sha of checker/fibonacci_multiplicity_0193.py
FAIL ROW-2026-0194/T1-enumerate  sha256_evidence is not the sha of checker/solution_families_c1_0194.py
FAIL ROW-2026-0195/T1-enumerate  sha256_evidence is not the sha of checker/window_variants_c2_0195.py
```

三张卡的 checker 脚本在冻结哈希之后被改过。`tools/feed_check.py` 连带 exit 1，另检出 `only 1 of 3 feeds present`。修法只有两条，须人拍板：重签三张卡的 `sha256_evidence` 并附"改脚本不改结论"的证据，或退回 `NO_CLAIM`。**不许绕过。**

## 残余（1 条，定理级理由）

| id | 属性 | 理由 |
|---|---|---|
| TS-enc-05 | 全局语义对应 | 全局语义保持是 meager 集（篇13 定理 6.2），不存在有限机器判据；由语法层（Lean 编译）+ 局部层（TS-enc-01/02）+ 人工登记三层覆盖 |

## 一条 policy（不进分母）

`TS-key-06 身份绑定密钥不做阈值化`：设计禁令，不是待办。审计器对 policy 行强制要求 `rule` + `enforcement`，缺一即 FAIL S4，防止伪装成机器守卫。

## 审计器用法

```
python tools/guardedness_audit.py --root .                    # 结构审计（本轮 PASS, exit 0）
python tools/guardedness_audit.py --root . --strict           # 红门即失败（本轮 exit 2）
python tools/guardedness_audit.py --root . --prev <上季快照>    # 加单调性 S3
```

S1 抓"清单写了个不存在的守卫"；S2 抓"human 当懒惰档"；S3 抓"清单悄悄缩水"；S4 抓"禁令伪装成守卫"。

**S2 在首轮就抓到清单自身的分类错误**：`TS-key-06` 原写 `human` + 语义理由，被判红；改判 `policy` 后正确。清单类工件的腐化确实发生在第一天。
