# PAT 申请单 — 11 件存量债修复批（2026-12-05 重发）

> 标准工件。每批任务书末尾固定本节；签发权按用户当次授权，agent 只递申请单＋挨探针。

## 1. 规格（唯一可签发版本）

| 项 | 值 |
|---|---|
| Token name | `agent-math-ledger-repair-2026-12-05` |
| Owner | `cangzeng` |
| Repository access | **All repositories**（单仓会因新仓反复 403） |
| Permissions | **Contents — Read and write only**；其余全部 none |
| Expiration | **7 天**（2026-12-05 → 2026-12-12） |
| 签发人 | 用户本人（密码由本人输入）；agent 只填表、验收、撤销 |
| 验收 | `POST /repos/cangzeng/agent-math-ledger/git/blobs` → **201**。顶层 `permissions` 显示 push/admin:true 不算证据 |
| 撤销 | 批次末撤销；只信 `GET /git/ref/heads/main` → 401 |

### 为什么是 7 天而不是 30 天

规矩⑤修订（2026-12-05 用户终审追加）：**有效期不是安全主控变量——最小权限＋禁强推分支保护＋usage 对账才是；长窗口必须三件套齐配，缺一即缩回 7 天。**

- C1 least-privilege：CONFIRMED（本单规格：Contents R+W only）。
- C2 branch protection：CONFIRMED（三支柱仓 `main`，rule ids 87423157 / 87423170 / 87423175，`allow_force_pushes=False`，UI 读回）。
- C3 weekly usage reconciliation：**SCHEDULED，未 CONFIRMED**（automation `07a9d4a0-1199-4116-ac83-c5113c4a7e21`，每周日 20:00；GitHub security log 侧数据尚未与 agent 工作日志对账）。

⇒ 三件套缺 C3，本笔自动缩回 7 天。这是加严型动作，按 A1 + A5 直接执行，不退回确认。

## 2. 为什么必须重发（三路写通道实测）

| 通道 | 读数 | 判词 |
|---|---|---|
| `_pat_token.txt`（上批 token） | `POST /git/blobs` → 401 `Bad credentials` | 批次末已撤，不可用 |
| `GH_TOKEN`（gh CLI） | `POST /git/blobs` → 403 `Resource not accessible by personal access token`；响应头 token expiration 2027-01-04 | 与上面是同一撤销凭证，不可用 |
| GitHub connector（`push_files`） | `POST /git/trees` → 403 `Resource not accessible by integration` | integration 无 contents:write，不可用 |
| CDP 网页写文件 | — | 用户明令退役，不用 |

⇒ 唯一剩余合规写通道 = Git Data API + 新 token。

## 3. 本笔 token 的用途（单 commit 优先）

1. 单 commit 推 11 件修复行（0104 补 `state_transition`；0107–0116 schema 归一化）。
2. 同批或次批推本地暂存文书：v0.4 Python exhaustive 后端登记案、`BACKLOG.md` B-4、H6 附录 B、三桥英文稿、今晚交接单、REPAIR 任务书、本申请单。
3. 记分牌正式重建与 Pages 刷新。
4. 批次末撤销并留痕。

## 4. 权限 picker 注意事项（上次踩坑）

- 点 `Contents` 默认落在 `read`；必须再点 Access → **Read and write** 才变 `write`。
- hidden input 必须从 `read` 变成 `write` 才算设置成功。
- 提交有两个按钮，必须点 `button[type=submit]`（全局 "Create" 会 strict-mode 冲突）。
- 签发后立刻抓 token 跑 201 探针；**不探到 201 不开工**。

## 5. 完成后的机器闸

- `python checker/check_register_v03.py rows --rulebook-tag v0.3-rulebook@<head>` → `CHECKER v0.3-MERGED DONE.` exit 0。
- `python _remote_blob_gate.py`（manifest 对撞远端树，双实现 head，blob 逐字节）→ ALL_OK；`--poison` → CAUGHT。
- 完工汇报走 JUDGMENT-FACTORY 附录 D：每行 blob sha＋字节数＋当次远端树对撞结果。
