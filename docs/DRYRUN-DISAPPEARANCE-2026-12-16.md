# 消失干跑回执（2026-12-16）

施工单 ④ 验收第一条：找一台干净机器（无凭据、无历史克隆），只凭继任页文本操作，
记录每一步的实际耗时和卡壳点，卡壳点逐个修文档。

## 1. 干跑机与起点

| 项 | 读数 |
|---|---|
| 机器 | 云主机 `vm`（Linux 6.6.95 x86_64；git 2.34.1；python3 3.12.11），时区 +08:00 |
| 凭据 | 无 ssh 钥；`ssh -T git@codeberg.org` → `Permission denied (publickey)` |
| 历史 | 干净目录 `/tmp/dryrun-2026-12-16/`，无任何既有克隆 |
| 读的文本 | `docs/SUCCESSION-2026-12-13.md`（自 clone 内读） |
| 时间 | 2026-12-16 08:19 (+08:00) 起 |

## 2. 步骤、耗时、结果

| # | 依据 | 命令 | 结果 | 耗时 |
|---|---|---|---|---:|
| 1 | §7.4 恢复方式 | `git clone git@codeberg.org:cangzeng/agent-math-ledger.git` | **卡住**：`Please make sure you have the correct access rights and the repository exists.`（publickey 被拒），rc=128 | 1 s |
| 1b | 试探 | `GIT_TERMINAL_PROMPT=0 git clone https://codeberg.org/cangzeng/agent-math-ledger.git` | `fatal: could not read Username for 'https://codeberg.org'` → Codeberg 仓私有，匿名 HTTPS 不行 | 1 s |
| 2 | 继任页未写（本次补入 §7.4） | `git clone https://github.com/cangzeng/agent-math-ledger.git` | OK：HEAD `f17b3244ce4dd6421842a4d26bb08b9a591e1781`，978 提交，tag 含 `shape-v0.1`、`v0.3-rulebook`、`v0.3-checker`，.git 2.9 MB | 2 s |
| 3 | §2 第 2 步 | `python3 tools/anchor.py --dir .anchor check` | `no queue at .anchor/queue.json — run: anchor.py init`；`anchors.json` 不存在 → §2 仍不可执行（§7.3 已记，干跑复现） | <1 s |
| 4 | 施工单④验收 | `python3 tools/iteration_snapshot.py --root .` | 输出 `SNAPSHOT window 2026-12-12..2026-12-16  base=b32dd18  local_head=f17b324  remote_head=null@2026-12-16T00:19:26Z`；`RESULT: ITERATION SNAPSHOT PASS` | ~1 s |
| 5 | 施工单④验收 | `python3 tools/guardedness_audit.py --root .` | `RESULT: GUARDEDNESS AUDIT PASS`；机器守卫 18/19（94.7%），残余 1/19：UNRUN TS-enc-04；清单 sha256 `1ef82b453b2d02534d4427c36cfe58d4030ce3095b51508acb42783b5f52298e` | <1 s |
| 6 | §3 字节核验 | `git hash-object --no-filters docs/SUCCESSION-2026-12-13.md` | `94611544996a487495de6aaa4ffb051de435c8be` = `HEAD:docs/SUCCESSION-2026-12-13.md` | <1 s |

## 3. 卡壳点 → 文档修正

- **K1（已改文档）**：§7.4「恢复方式」只给了 `git clone git@codeberg.org:…`。Codeberg 仓是私有的，干净机没有钥，第一条命令 1 秒即死在
  `Permission denied (publickey)`。已补入 §7.4：Codeberg 走 Codeberg 专用钥（在纸质卡）；
  匿名恢复路径是公开 GitHub 仓 `https://github.com/cangzeng/agent-math-ledger.git`（实测 2 s，HEAD `f17b324`，978 提交，含 tag）。
- **K2（复现既有记录，未新增缺陷）**：§2 续锚程序在干净机仍不可执行——`anchors.json` 与 `.anchor/queue.json` 都不存在；
  第 2 步 `anchor.py check` 回 `no queue … run: anchor.py init`。与 §7.3 一致；补件等主网锚定施工单 ①。
- **K3（UNMEASURED）**：干跑机上没有纸质卡，§7.2 的「解密 → 解包 → 逐文件 sha256 4/4；`ssh-keygen -y` 确认公钥指纹」
  在这台机器上**没测**，记为 UNMEASURED，不冒充已过。

## 4. 死手测试信号（实测一次，不上真链、不动真钥）

按登记册周期：`data/machine-guardedness.json` TS-key-03「心跳 ≤ 36h，负龄算 FAIL」；
`tools/anchor.py` DEFAULT_POLICY `heartbeat_hours=36`、`timelock_hours=48`、`max_exposure_usd=20.0`。
全部在临时目录 `/tmp/dryrun-2026-12-16/deadman/.anchor`（不进仓）。

| 步 | 命令 | 读数 |
|---|---|---|
| init | `anchor.py --dir … init` | `initialised … (timelock 48h, heartbeat 36h, ceiling $20.00, sig_alg ed25519)` |
| add | `anchor.py --dir … add --to 0x000…0000 --amount 0.01 --memo "DEAD-MAN TEST SIGNAL 2026-12-16 — not a chain tx — no key touched"` | `queued a1 ($0.01 -> 0x000…0000); broadcast opens 2026-12-18T08:19:49+08:00` |
| check（当时） | `anchor.py --dir … check` | I0–I6 全 PASS；`I4 PASS heartbeat 0.0h old, 1 queued`；`RESULT: CLEAR`，rc=0 |
| check（+37h，`--now 2026-12-17T21:19:49+08:00`） | `anchor.py --dir … --now … check` | **`I4 FAIL heartbeat 37.0h old, 1 queued — rearm required`**；`RESULT: BLOCKED`，rc=1 |
| 补心跳 | `anchor.py --dir … --now … heartbeat` | `heartbeat at 2026-12-17T21:19:49+08:00`（事件 2 → 3，I0 链仍完整） |
| 再 check | `anchor.py --dir … --now … check` | `I4 PASS heartbeat 0.0h old, 1 queued`；`RESULT: CLEAR`，rc=0 |

「继任页能收到」= §2 第 5 步用的判据（`check` 仍 CLEAR 且心跳 < 36h）读的就是上面 I4 的同一行数
（`last_heartbeat` 写进 `.anchor/queue.json`，并经事件链 I0 校验）。过了 36h 不心跳，闸自己拦（BLOCKED）；补心跳后放行（CLEAR）。

## 5. 第二管理员——诚实的缺口声明（2026-12-16）

**无候选。单登记官 = 已知风险。** 机器侧（权限表、双签流程、PQC 共签）在 12-14 基线里；
人选侧（第二个具备签署能力的活人）为空。此条以带日期的记录写入继任页 §8，
day-90 卷宗成卷时引此条——卷宗目前尚不存在，所以现在只落在本回执与继任页。

## 6. 验收对照

| 施工单④验收项 | 落点 |
|---|---|
| 干跑回执 | 本文件 |
| 继任页更新 diff | `docs/SUCCESSION-2026-12-13.md` §7.4 补记 + §8 新增 |
| 死手测试信号收到记录 | 本文件 §4（临时队列，不上链、不动钥） |