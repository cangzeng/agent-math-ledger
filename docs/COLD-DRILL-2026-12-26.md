# 冷备演练回执（2026-12-26）

对应 `未来做.md` 中 2026-12-25/26「冷备演练」排期。范围：镜像同步 + 独立临时目录干净克隆 + 删除重建 + 读侧与工具复验。纸质卡解密与离机副本仍为人工项，未冒充通过。

## 1. 基线

| 项 | 读数 |
|---|---|
| 演练前 GitHub `main` | `56ffb73e4fcc7f7085a4c3783f1dfca8200f838c` |
| 演练前 Codeberg `main` | `ac52e33209b3e9227ee6018aa1838acfffc35965`（落后 56 个提交） |
| 同步方式 | `git push git@codeberg.org:cangzeng/agent-math-ledger.git 56ffb73...:refs/heads/main`，快进 |
| 同步耗时 | 12.57 s |
| 同步后回读 | Codeberg `main = 56ffb73e4fcc7f7085a4c3783f1dfca8200f838c`，与 GitHub 逐字符一致 |
| tag 对照 | GitHub 5 个，Codeberg 5 个，名称集合一致，无缺项 |

## 2. 独立临时目录演练

工作目录：`D:\Doubao工作区\2026-12-26\cold-drill-20261226\`（不在主工作克隆内；主工作克隆未删、未改）。
远端：`git@codeberg.org:cangzeng/agent-math-ledger.git`（私有，SSH 码钥）。系统时间 +08:00。

| 步骤 | 结果 | 耗时 |
|---|---|---:|
| `clone1`（单分支 main） | rc=0；HEAD `56ffb73`；1,354 提交；5 tag；含 `.git` 17.08 MB | 308.93 s |
| `verify_anchor.py --root .`（clone1） | 5/5 MATCH；root `e5760bfc38e2`；`RESULT: PASS` | 0.29 s |
| `iteration_snapshot.py --root .`（clone1） | `RESULT: ITERATION SNAPSHOT PASS`；window `2026-12-12..2026-12-26` | 2.89 s |
| `anchor_sender.py selftest`（clone1） | 16/16 | 0.52 s |
| `reclaim_check.py --selftest`（clone1） | 10/10 | 0.25 s |
| 删除 `clone1` | rc=0；目录已不存在 | 34.54 s |
| `clone2` 重建 | rc=0；HEAD `56ffb73` | 305.39 s |
| `verify_anchor.py --root .`（clone2） | 5/5 MATCH；root `e5760bfc38e2`；`RESULT: PASS` | 0.50 s |
| `iteration_snapshot.py --root .`（clone2） | `RESULT: ITERATION SNAPSHOT PASS` | 2.43 s |

原始读数：`D:\Doubao工作区\2026-12-26\cold-drill-20261226\readings.json`（非仓内文件）。`clone1`、`clone2` 已在记录后删除，只留读数。

## 3. 卡点与边界（诚实口径）

| 编号 | 观察 | 性质 |
|---|---|---|
| K1 | Codeberg 干净克隆单次约 305–309 s（17.08 MB，1,354 提交），两次一致；不是卡死，但冷重建预算应留 ≥6 分钟 | 性能观察；非失败 |
| K2 | 纸质卡解密 → 解包 → 逐文件 sha256 → `ssh-keygen -y` 指纹核对路径，本机无纸质卡，未测 | **UNMEASURED**；仍属人工步骤 |
| K3 | 两次克隆都在同一台 Windows 机、同一块 D 盘；不是离机副本 | 未解决：离机副本仍不存在 |
| K4 | 删除的是临时目录 `clone1`，不是用户的主工作克隆；主工作克隆未做删除演练 | 边界：破坏性范围限于临时目录 |
| K5 | 本次未读取私钥、未签名、未广播；`data/anchors.json` 仍为 0 批次 | 未越界 |
| K6 | `docs/SUCCESSION-2026-12-13.md` 是 `data/anchor-set.json` b01 的钉死条目，本次不改它，避免读侧 root 失效 | 后续若要改继任页，须同步重建 b01 并复核 |

## 4. 本回执落库后的同步

本回执以 docs-only 提交合入 `main` 后，再把 Codeberg `main` 快进到合并后的最终提交；最终同步读数记入 `D:\未来1.DOC` 与当日交付说明，不回写本文件（避免无限追尾提交）。

## 5. 结论

在「不碰纸质卡、不删主克隆」的边界内，冷备演练可自动化的段落已跑通：Codeberg 镜像追平 GitHub `main`，从 Codeberg 干净克隆可复算读侧 anchor 根 `e5760bfc38e2`、通过 iteration snapshot，并跑通新增 sender / reclaim 自测；删除临时克隆后重建再次通过。纸质卡路径、离机副本、继任干跑中的 K3 仍留给人工与后续排期。