# GUARDEDNESS 2026-12-13 — 安全属性机器守卫清单（人读摘要）

机读真源：`data/machine-guardedness.json`（sha256 `0508eea4b28f9b45…`，19 行）。
审计器：`tools/guardedness_audit.py`（三道结构检查 S0–S4）。
被审对象：`cangzeng/agent-math-ledger` @ `f04e6c4`，工作区干净（`git status --porcelain` 0 行）。

## 一句话读数

**11 道机器门、19 条属性、18 条进分母：已建成 15/18 = 83.3%，当下跑绿 13/18 = 72.2%，残余 3/18 = 16.7%。**
提案里估的「七成」偏低一点；但**两道门是红的**，所以"建成"与"跑绿"差的这 11.1 个百分点不是统计噪声，是实欠。

## 逐层分布

| 层 | machine | machine-red | human | absent | policy | 合计 |
|---|---|---|---|---|---|---|
| 散列 | 1 | 1 | 0 | 0 | 0 | 2 |
| 编码 | 3 | 1 | 1 | 0 | 0 | 5 |
| 自举 | 2 | 0 | 0 | 1 | 0 | 3 |
| 制度 | 2 | 0 | 0 | 1 | 0 | 3 |
| 密钥 | 5 | 0 | 0 | 0 | 1 | 6 |
| **合计** | **13** | **2** | **1** | **2** | **1** | **19** |

## 实跑到的两个红门（本轮真读数，非推测）

**TS-hash-01 `tools/provenance_selftest.py`：exit 1，11 个子用例 8 过 3 红。**

```
FAIL ROW-2026-0193/T1-recompute  sha256_evidence is not the sha of checker/fibonacci_multiplicity_0193.py
FAIL ROW-2026-0194/T1-enumerate  sha256_evidence is not the sha of checker/solution_families_c1_0194.py
FAIL ROW-2026-0195/T1-enumerate  sha256_evidence is not the sha of checker/window_variants_c2_0195.py
```

三张卡的 checker 脚本在冻结 `sha256_evidence` 之后被改过。**这不是守卫坏了，是守卫抓到了真事**——但它让 `backend-gate.yml` 在 main 上处于红态，也让 TS-enc-03（`feed_check`，exit 1）连带红。

修法只有两条，必须选一条并留痕：把三张卡的 `sha256_evidence` 重签为新脚本哈希（等于重新冻结，须说明"改脚本不改结论"的证据），或把三张卡退回 `NO_CLAIM`。**不许绕过。**

**TS-enc-04 `build_external_pages.py`：本轮未复跑。** 它在原地写 `external/`，跑一次就可能把工作区弄脏（刚才跑 `exhaustive_total_coloring.py 30` 已写过 `data/ROW-2026-0130-witness.json`，比对后还原，`git status` 复归 0 行）。这道门的判据是 CI 里的 `git diff --exit-code external/`，本机审计只核"存在且有 CI 挂钩"，如实标 UNRUN。

## 三条残余（都有定理级理由，不是懒惰档）

| id | 属性 | 理由 |
|---|---|---|
| TS-enc-05 | 全局语义对应 | 全局语义保持是 meager 集（篇13 定理 6.2），不存在有限机器判据；由语法层（Lean 编译）+ 局部层（TS-enc-01/02）+ 人工登记三层覆盖 |
| TS-boot-01 | 验证环境一致性 | **未建**：`run_proof` 收据无 `env_digest`，`tools/env_drift_check.py` 不存在 |
| TS-inst-03 | 注册员失联判定 | **未建**：`tools/registrar_presence.py` 不存在，`SUCCESSION-2026-12-13.md` 里仍是散文条款 |

两条 absent 是 Phase 2 的真实工作量，不是清单能"写"出来的。

## 一条 policy（不进覆盖率分母）

`TS-key-06 身份绑定密钥不做阈值化`：这是设计禁令，不是待办。阈值化 closer 会把"此人之手笔"变成"三台机器之合意"，签名语义被改写。机器化它等于把语义禁令当可优化项，所以审计器对 policy 行要求 `rule` + `enforcement` 两字段（缺一即 FAIL S4），不许伪装成机器守卫。

## 审计器怎么用

```
python tools/guardedness_audit.py --root <repo> --spec data/machine-guardedness.json        # 结构审计，本轮 PASS（exit 0）
python tools/guardedness_audit.py --root <repo> --spec ... --strict                          # 红门即失败，本轮 FAIL（exit 2）
python tools/guardedness_audit.py --root <repo> --spec ... --prev <上季快照>                  # 加单调性 S3
```

S1 抓"清单写了个不存在的守卫"（本轮靠它把 `env_drift_check.py`、`registrar_presence.py` 判成 absent 而不是 machine）；S2 抓"human 当懒惰档"（本轮靠它把 TS-key-06 从 human 里踢出去，逼出 policy 这个正确分类）；S3 抓"清单悄悄缩水"（下季起生效）。

**S2 在本轮已经抓到一个真错**：TS-key-06 原本写 `status: human` + 语义理由，被 S2 判红。这是审计器第一次跑就抓到自己清单里的分类错误——清单类工件的腐化确实发生在第一天。
