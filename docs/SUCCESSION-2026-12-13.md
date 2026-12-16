# 继任与续锚（一页纸）

**原则**：本文**不含任何密钥材料，也不含任何密钥位置**。位置只写在两处异地的纸质卡上。这份文件的作用是：当你不在了，别人知道"该做什么、按什么顺序做、什么时候算做对了"。

---

## 1. 钥匙清单（位置一栏故意留空，见纸质卡）

| 对象 | 用途 | 形态 | 谁可动 | 丢失/失守后果 |
|---|---|---|---|---|
| closer 签名密钥 | 判词与闭合的身份签名 | 单钥，离线 | 仅本人 | 已发出的签名全部失去可追溯性；**不阈值化**（阈值化会改签名语义） |
| 锚定钱包私钥 | 链上锚点 | 单钥（2-of-3 未就位） | 仅本人，且经 `anchor.py` 闸 | 见证词被改写；敞口上限 $20 兜底 |
| 取消纸钥 `cancel-paper-1` | 48h 内撤销任意待发锚点 | 纸，离线，异地 | **不包含本人日常设备** | 时间锁退化为"等两天"，胁迫抵抗归零 |
| GitHub 账号 | 发布面 | 平台托管 | 本人 + 平台 | 账号丢失不等于历史丢失（有外部镜像与链上锚点） |
| 账本登记目录 | 事实源 | 本地 + 哈希链（sha256 逐行） | 本人 | 历史行不可改；改动须重签其后所有行 |
| GPG `gpg-future`（预留槽位） | 长期仓库身份（提交/标签签名） | 建成即 **hybrid: ed25519 + SLH-DSA 双签** | 本人 | 任一算法被破不影响另一验证路径；验证顺序 ed25519 → SLH-DSA 与公钥自描述同步发布 |

算法的可迁移性（crypto-agility）：每件收据、每条锚定事件、每一行钥匙登记都带 `sig_alg` 字段。这个字段从 2026-12-14 起**不许缺省**——它不承诺安全，只保证将来换锁时不必考古。

## 2. 续锚程序（六步，每步有判据）

1. 取回钱包访问权（纸质卡第一处）→ **判据**：能读出地址且与 `anchors.json` 最后一笔一致。
2. 跑闸：`python tools/anchor.py check` → **判据**：`RESULT: CLEAR`。
3. 入队：`add --to <锚点地址> --amount <额度> --memo <本次内容摘要>` → **判据**：打印出 `broadcast opens <时刻>`。
4. 等满 48 小时。期间任何异常 → 立刻走第 3 节报警流程。
5. 广播前再跑一次 `check` + `heartbeat` → **判据**：仍 CLEAR，且心跳 < 36h。
6. 广播并入账 → **判据**：链上回读到的交易哈希写进 `anchors.json`，与入队记录逐字段对齐。

任何一步判据不过，**停**。停不是失败，停是这条程序正常工作。

## 3. 报警流程（48 小时窗口怎么用）

| 时间窗 | 谁 | 做什么 |
|---|---|---|
| 0–6h | 本人 | 不再签名任何东西；把待发项全部 `cancel`（用纸钥）；通知第二处纸卡持有人"我可能被胁迫" |
| 6–24h | 第二处持有人 | 核对本人是否失联；必要时用纸钥取消全部在途项（不需要本人同意） |
| 24–48h | 双方 | 若确认失联 → 纸钥取消到底；若确认误报 → 重新心跳、重新入队 |
| >48h | — | 闸已自动放行；此时只能靠链上记录追责，不能靠延迟 |

## 4. 注册员可替换条款（条文草稿，待并入 rulebook）

> **Art.19（注册员可替换）**
> 19.1 注册员是职务，不是身份。职务持有人丧失行为能力、失联超过 30 日、或经 Art.18 式投票 2/3 认定不胜任时，可由投票指定继任者。
> 19.2 继任者继承的是**程序**（本文件第 2 节）与**公开记录**，不继承任何私钥。私钥不进入继任流程，只进入"重新生成 + 重新锚定"流程。
> 19.3 替换事件本身必须入册：一条 `history` 记录，写明时间、依据条款、投票结果、执行人。
> 19.4 本条不得由单人修订；修订须走 Art.18 同款投票。

这一条是整份文件的关键：**制度层做到位，"钥匙分散"才不是给人看的摆设**——换个人也能续，才叫去中心化。

## 5. 未就位项

| 项 | 状态 | 触发条件 |
|---|---|---|
| 2-of-3 分片（含能说不的外部共签人） | 未就位 | 外部引用 ≥3 次，或首笔非自付赏金入账 |
| 外部镜像第二处（GitHub 之外的裸仓） | 待确认 | 本季度内补上 |
| 纸质卡第二处异地存放 | 待确认 | 与上一项同批完成 |

## 6. 年度复核（每年 12-13 做三件）

1. `anchor.py check` 跑一遍，存档；2. 两处纸质卡是否都还能取出；3. Art.19 是否已真并入 rulebook（不是"打算并入"）。

## 7 2026-12-15 核验记录（只记数值，不记位置）

第 1 节定的规矩是"位置只写在纸质卡上"，本节遵守它：下面全是可在任何机器上复核的数值，没有一处指向某个盘或某个柜子。

### 7.1 私钥文件确实是那一把

| 项 | 读数 |
|---|---|
| 私钥文件 sha256 | `ca052bc46e345ea1e676ba53dacb92aa0b5d7738e54b685912d17c71f7192139`（464 B） |
| 封装 | `openssh-key-v1`，`ciphername=aes256-ctr`，`kdfname=bcrypt`（带口令） |
| 公钥指纹（raw 32 B 的 sha256） | `fc3e82b1cba27699f8081f321291777c42875b489c7a15225a91018440b08fde`，与 `data/keys-registry.json` 的 `closer-2026-12-13` 逐字符相同 |
| 文件权限 | 已去继承：本人 R + SYSTEM/Administrators F。改前是 `Everyone:(F)`——口令挡得住读取，挡不住把整个文件替换掉 |
| 介质登记口径 | 登记**盘序列与卷序列**，不登记盘符。外置盘拔下时会在分区表里整个消失（2026-12-15 21:0x 实测），盘符或"某分区有没有"都是时点快照，写进卷宗就会骗到继任者 |

### 7.2 密封备份（第二份；同机，非异地）

| 项 | 读数 |
|---|---|
| 容器 | 单文件，OpenSSL `aes-256-cbc` + `pbkdf2`（600 000 迭代）+ salt，口令独立 |
| 容器 sha256 | `152eaedb4f34db2d5d70f43ea8c208b71ea35955bbe3f3d9d8301087b56e8b9e`（20 512 B） |
| 内容 | `closer_ed25519`、`closer_ed25519.pub`、`c6_closer_availability.md`、`_fp.py`（tar 明文 sha256 `cdd4d2426344f03d530efa25f9eedbf163342857f008bc18b48955d0ff230917`） |
| 回读校验 | 解密 → 解包 → 四件逐文件 sha256 比对，4/4 相同 |
| 口令 | **只存在于两份纸质卡**，不在本仓、不在任何数字副本（数字形态的卡在打印后即删） |
| 容器位置 | 写在纸质卡上，不进本文件 |
| 两份副本所在介质 | ① USB 移动硬盘，盘序列 `NAA78BBK`；② USB 移动硬盘，盘序列 `WX72A369EY8P`。**两块都不是系统盘** `FORESEE XP2000G512G`。两份 sha256 与上表逐字符相同、各 20 512 B |
| 仍缺什么 | **离机副本尚不存在**。两份都在同一间屋里，只挡单盘故障，挡不住火灾、失窃、水浸。要成立"异地"，必须人工把容器拷到本机之外的介质——这步只能人做，脚本做不了 |
| 混合存放的风险 | 用户把私钥、容器、纸质卡的可读文本都放到了同一块 USB 盘上。单盘失窃 = 同时失去一层保护（私钥自身仍有 bcrypt 口令，故不是一击全破，但两层变一层）。允许这样放的前提是：口令行不在盘上的副本里 |

2026-12-15 22:0x 复核更正：本节原标题写作"异地第二份"，**不成立**。当时容器只有一份，落在系统盘 `disk0` 的另一个分区（C 与 F 同为 `disk0`，只是分区不同），连"第二块盘"都算不上。已改为：副本落到独立物理盘 `disk1` 并逐字符校验，标题从"异地"降为"同机"。

取出程序（任一打印件背面都有一份）：解密 → 解包 → 比对 §7.1 的私钥 sha256 → 用 `ssh-keygen -y` 确认公钥指纹 → 照 §2 或当面签署。任一步数值不符即停，别猜。

### 7.3 §2 的可执行性：实测不支持

§2 的六步现在**跑不通**，缺件而非纪律松弛：

- 第 2 步 `tools/anchor.py check`——`anchor.py` 是广播前闸门（I0–I6），文件自述 "Nothing here touches a chain, a key, or the network"；链侧发送器在代码里写作 "added later"，**未就位**。
- 第 1 / 6 步引用的 `anchors.json`——**不存在**；三仓 grep `sepolia|base-mainnet` 命中 0，无任何测试网或主网批次记录。

所以 §2 目前是设计稿，不是可执行程序：照它操作会在第 2 步停住。停不是失败，但把不可执行的程序写成可执行的口吻，就是负债。补件时点：主网锚定施工单 ① 的写侧。

### 7.4 镜像（第二个托管点，2026-12-15 建立）

| 项 | 读数 |
|---|---|
| 远端 | 名为 `codeberg`，仓库 `cangzeng/agent-math-ledger`，**私有** |
| 传输 | 只有 22 端口 SSH 可用；`ssh.codeberg.org:443` DNS 解析失败，`codeberg.org` 的 HTTPS 在本机被掐（rc=56），故无 443 备用入口 |
| 专用钥 | `id_ed25519_codeberg`，指纹 `SHA256:XNV0Shz3a1Br+M/Mom8zBLpNvIK6Qs2ISc+PDAA9xHo`，**无口令**，ACL 仅本人读写。与 §7.1 的签名钥用途分离，互不代偿 |
| 首次推送 | 975 个提交全量；远端 `refs/heads/main` = `7b7538131d5f387baeed87fd199f3ad81217777b`，与本地逐字符相同 |
| 恢复方式 | 本机全损时：`git clone git@codeberg.org:cangzeng/agent-math-ledger.git`，然后按 §7.2 取出签名钥 |

两个当场踩到的坑，写下来省下一次：

1. **`ssh-keygen -N '""'` 在 PowerShell 里会把两个双引号当成口令本体**，钥变成有口令的；后果是 `ssh` 明明打印 "Server accepts key"，紧接着仍是 `Permission denied (publickey)`——因为 `BatchMode=yes` 下无法提示输口令，签名根本没发出去。判别法：`ssh-keygen -y -P '' -f <钥>` 若报 `incorrect passphrase` 就是被包了口令。去口令：`ssh-keygen -p -P '""' -N '' -f <钥>`。
2. **本仓原本是浅克隆**，直接推到新远端会 `remote rejected ... (shallow update not allowed)`。先 `git fetch --unshallow <原远端>` 补全历史再推。
3. **仓内原有的 `core.sshCommand` 会劫持所有远端**：本仓曾设 `core.sshCommand = ssh -p 443 -i …id_ed25519_gh`，于是推 codeberg 时也被强制走 443 端口与 github 的钥，报 `Connection closed by 217.197.84.140 port 443`。环境变量 `GIT_SSH_COMMAND` 能临时压住它，所以先前用环境变量推成功、去掉后就失败。根治办法：删掉 `core.sshCommand`，把端口与钥按 Host 段分工写进 `~/.ssh/config`（`Host ssh.github.com` 用 443 + `id_ed25519_gh`；`Host codeberg.org` 用 22 + `id_ed25519_codeberg`）。现已如此，两个远端在无任何环境变量下均可读：`gh-ssh` 与 `codeberg` 都是 `80db45d29cdb7437dac78eb101efa95633777f97`。

**2026-12-16 干净机器干跑补记**：上面「恢复方式」那一行只给了 Codeberg 的 SSH 地址，而 Codeberg 仓是**私有**的。
云主机（无凭据、无历史克隆）照原文执行 `git clone git@codeberg.org:cangzeng/agent-math-ledger.git` 回
`Permission denied (publickey)`（rc=128，1 s），匿名 HTTPS 回 `could not read Username` —— **走 Codeberg 要有 Codeberg 专用钥（在纸质卡上）**。
**匿名恢复路径**：公开 GitHub 仓 `git clone https://github.com/cangzeng/agent-math-ledger.git`
（2026-12-16 实测 2 s，HEAD `f17b324`，978 提交，含 `shape-v0.1`、`v0.3-rulebook` tag）。本机全损时先走这一条，或用纸质卡上的 Codeberg 钥。

## 8 2026-12-16 消失干跑、单登记官风险入册、死手测试

**干跑**（云主机 vm，无凭据、无历史克隆；全文 `docs/DRYRUN-DISAPPEARANCE-2026-12-16.md`）

| 步 | 读数 |
|---|---|
| 照 §7.4 原句 clone Codeberg | `Permission denied (publickey)`，rc=128，1 s（卡壳点 K1，已在 §7.4 补记修掉） |
| `git clone https://github.com/cangzeng/agent-math-ledger.git` | OK 2 s；HEAD `f17b3244ce4dd6421842a4d26bb08b9a591e1781`，978 提交，tag `shape-v0.1` 在 |
| `python3 tools/iteration_snapshot.py --root .` | `RESULT: ITERATION SNAPSHOT PASS` |
| `python3 tools/guardedness_audit.py --root .` | `RESULT: GUARDEDNESS AUDIT PASS`；机器守卫 18/19，残余 1/19（UNRUN TS-enc-04） |
| `python3 tools/anchor.py --dir .anchor check` | `no queue at .anchor/queue.json — run: anchor.py init`（§2 不可执行，§7.3 复现） |

**单登记官 = 已知风险（2026-12-16 记）**：第二管理员无候选。机器侧（权限表、双签流程、PQC 共签）在 12-14 基线里；人选侧为空。
此条入册；day-90 卷宗成卷时引本节。

**死手测试信号**（2026-12-16 08:19 +08，临时目录 `/tmp/dryrun-2026-12-16/deadman/.anchor`，不上链、不动真钥）

- `init` → timelock 48h / heartbeat 36h / ceiling $20.00 / sig_alg ed25519
- `add a1 --amount 0.01 --to 0x000…0000 --memo "DEAD-MAN TEST SIGNAL 2026-12-16 — not a chain tx — no key touched"` → `broadcast opens 2026-12-18T08:19:49+08:00`
- `check` 当时 → I0–I6 全 PASS，`I4 PASS heartbeat 0.0h old, 1 queued`，`RESULT: CLEAR`，rc=0
- `--now 2026-12-17T21:19:49+08:00 check`（+37.0h）→ `I4 FAIL heartbeat 37.0h old, 1 queued — rearm required`，`RESULT: BLOCKED`，rc=1
- `--now … heartbeat` → `I4 PASS heartbeat 0.0h old, 1 queued`，`RESULT: CLEAR`，rc=0

周期依据：`data/machine-guardedness.json` TS-key-03「心跳 ≤ 36h，负龄算 FAIL」= `tools/anchor.py` 的 `heartbeat_hours=36`。
「继任页能收到」读的就是 §2 第 5 步同一行数（`last_heartbeat` 写入 `.anchor/queue.json`，事件链 I0 校验通过）。