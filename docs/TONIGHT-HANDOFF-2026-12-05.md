# TONIGHT-HANDOFF-2026-12-05.md — 今晚本地准备交接单

> 时间格：今晚（纯本地，零 PAT、零 CDP、零 outreach、零新行）。全部产物只落本地，**未推链**。
> 用户本人两项动作（PAT 重发、GAP 签字）只递材料，不代签。

## 1. 已完成的本地活

| # | 活 | 产物 | 状态 |
|---|---|---|---|
| 1 | Python-exhaustive 后端登记案 | `claims/PROPOSAL-v0.4-PYTHON-EXHAUSTIVE-BACKEND.md`；`docs/BACKLOG.md` B-4 | 已暂存；12-12 随修正案提交；Art.18.2 未动 |
| 2 | H6「同一工件、两家法院」互操作设计稿 | `docs/SHELF-LIST-v1.md` 修订附录 B | 载荷/格式/触发器/上限齐；12-09 转绿＋签字后才出任务书 |
| 3 | 记分牌重建脚本 dry-run | `docs/SCORECARD-DRYRUN-2026-12-05.md`；`scoreboard/build_scoreboard.py` 本地加 `series_inventory()` | 全册被 11 件存量债挡住；隔离诊断版 `rows=119 demand=4.0`，`external-refutations=6` |
| 10 | 三桥英文 PDF 成稿 | `local/bridges/*.pdf` + `*.html` + `README.md`（sha 在 README） | 三份 `%PDF-1.4` 已生成；L1 桥梁提案，未推未投 |

## 2. 本周（不在今晚执行）

- 12-09：LeftToSolve 四探针复探，含 status 页 RH 行专项；读数落定后才生成 H6 发帖任务书。
- C6 零动作观察：merktop 第五天、Zambo 双未答第四天；只看不动，沉默协议全日有效。

## 3. 递给用户的材料

### 3.1 PAT 重发申请规格（用户本人签发）

- name：`agent-math-ledger-write-2`（或用户自定）
- resource：**All repositories**（单仓会因新仓反复 403）
- permissions：仅 **Contents: Read and write**；其他权限一律不选（metadata 只读是 GitHub 强制项）
- expiry：30 天；签发后立即写 TOKEN-AUDIT 一笔
- 权限 picker 陷阱：点 Contents 默认 `read`，须再点 Access → Read and write，hidden input 的 `contents` 必须变成 `write`
- 提交陷阱：页面有两个 "Generate token"，须点 `button[type=submit]` 那个
- 唯一验收：`POST /repos/cangzeng/agent-math-ledger/git/blobs` 返回 **201**；顶层 `permissions` 显示 push/admin:true 不算证据
- 批次末：撤销＋页面刷新确认＋`GET /user` 401 坐实
- 本轮不代签、不代发；agent 只递申请单并挨探针

### 3.2 GAP 决策签批页（用户本人拍板）

| 选项 | 内容 | 代价/后果 |
|---|---|---|
| A（推荐） | 押 Python-exhaustive 登记案；GAP 降为长期项 | 12-12 规则投票通过后 0130/0131 机械翻 VERIFIED；证据已在链（commit `96213455`） |
| B | 装一台 GAP 4.13 并重跑同一 canonical 图 | 本机 winget 无包；需另找机器/安装源；即使跑通仍需 Art.18.2 授权路径 |

**签字栏（留空，待用户本人填）**：`选择：____  日期：____  签字：____`
本 agent 不代签。用户推荐 A，但签批权在用户本人。

## 4. 明确的阻塞

- 记分牌「PAT 一到推一次就刷新 Pages」目前不成立：全册 checker 拒 0104（history/state 不一致）与 0107–0116 十件顶层 `metadata` 越界。修这些需要新任务书，今晚不做。
- 本交接单与上述四件产物均未推链；PAT 到手后需单独一批推送，且推送前不得把本地稿称为 in-repository。

## 5. 17:00 追加：30 天窗口的两个补偿控制（规矩⑤修订）

> 用户终审原注记已入 SOUL 规矩⑤⑦、用户级 MEMORY hotptr、`D:/AGI/guardrails/TOKEN-AUDIT-2026-11-30.md`；本文件只记执行面。

- **有效期不是安全主控变量**：默认 7 天，本笔 30 天至 **2027-01-04**；长窗口必须「最小权限＋禁强推分支保护＋usage 对账」三件套齐配，缺一即缩回 7 天。
- **补偿一（admin 手动，agent 不代点）**：用户 17:07 确认三支柱仓＝`agent-math-ledger`（正主，先点）／`judgment-factory`／`rigid-crypto-solutions`。点击路径：Settings → Branches → Add branch ruleset（或 classic rule）→ `main` → Do not allow force pushes → Create。开了它，令牌被盗最坏结局从「历史重写灾难」降级为「追加垃圾提交的可恢复麻烦」。语料仓五兄弟优先级低一档（可顺手点或留季度巡检），但只读性质意味着被强推篡改最不易察觉，巡检别漏。新仓纪律：建仓即设禁强推；agent 无 admin，建仓后只报坐标，用户 30 秒内补点或把「建新仓」列入本人签发清单。
- **补偿二**：GitHub security log（时间/IP/动作）↔ agent 工作日志，每周对一次，异常即撤。每周日 20:00 自动提醒已建。
- **日历已建**：2027-01-04 09:00 到期/撤销检点；2026-12-06 10:00 本周分支保护补检（未做记 F 级流程违例）。
- **机器闸**：`_pat_triple_control_gate.py` ＋ `_pat_controls.json`。当前 **FAIL**（C2 三仓未核实、C3 未对账）即如实反映现状，不把「应该开了」写成 PASS；闸只读本地控制记录，不冒充远端验证。
