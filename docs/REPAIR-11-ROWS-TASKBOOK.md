# REPAIR-11-ROWS-TASKBOOK.md — 11 件存量债修复批任务书

> 用户 2026-12-05 17:05 下一单。性质：**PAT 时代第一单写操作**。
> 红线：不动语义内容；不注册新行；不走 CDP；完工汇报走 JUDGMENT-FACTORY 附录 D（blob sha＋trees 对撞＋双实现 head）。

## 0. 本地执行状态（2026-12-05，写盘前）

- **已完成（纯本地）**：从权威 head `96213455cd174251ee495e023d687b397b662ecd` 归档 130 行；11 件债行已修复；语义零改动自检 `removed_values=0`（11/11）；checker v0.3 全册 **PASS**，`CHECKER v0.3-MERGED DONE.` exit 0，130 行，`EXTERNAL DEMAND TOTAL 8.0`（0006=4.0 + 0104=4.0；dry-run 隔离态的 4.0 是缺 0104 的读数，不是本批复原后的读数）。
- **未完成（写权限）**：三路写通道全部实测不可用——`_pat_token.txt` 401；`GH_TOKEN` 403（同一撤销凭证）；GitHub connector `push_files` 403 `Resource not accessible by integration`。CDP 写文件按用户令退役。
- **PAT 规格**：见 `docs/PAT-REQUEST-2026-12-05-REISSUE.md`（7 天，因 C3 usage 对账未 CONFIRMED 按规矩⑤缩回）。
- **未开工判词**：不上链就不称完成；本地 checker PASS 只证明内容合格，不证明送达。

## 1. 债务清单（由 checker v0.3 全册 dry-run 坐实）

| 类别 | 行 | 症状 |
|---|---|---|
| history/state 不一致 | ROW-2026-0104 | `history` 止于 `governance_annotation`，`certificate_status.state=VERIFIED`；checker `prev=SUSPENDED != VERIFIED` |
| 顶层越界＋缺必填件 | ROW-2026-0107–0116（10 件） | 顶层 `metadata` 越界；且缺 `proposition_registration`、`protocol_slots`、`budget`、`marker_scope`、`alignment L0-L3`；history 用 `ts` 而非 `timestamp` |

## 2. ROW-2026-0104 增量补丁（不动其他字段）

在 `history` 末尾追加**一条**：

```json
{
  "timestamp": "<实际 closure 时刻 ISO8601，从既有治理文书取，不手写现在>",
  "event": "state_transition",
  "to": "VERIFIED",
  "closure_actor": "self",
  "note": "SUSPENDED -> VERIFIED; certificate reference: <既有证书 sha/指针，照抄 certificate_status.certificates>",
  "source": "docs/ADJUDICATION-EXTERNAL-CERT-ISSUER.md + ERR-ADJ-2026-001 勘误"
}
```

`legal_transition(SUSPENDED, VERIFIED)` 恒真，无需 dual marks；其余六字段字节不变。

## 3. ROW-2026-0107–0116 schema 归一化（语义零改动）

逐件做以下结构搬运，原文字段值逐字保留：

1. 顶层 `metadata` → `object_registration.metadata`（checker 只禁顶层越界，不改任何元数据值）。
2. `object_registration.proposition_registration` → 提升到顶层 `proposition_registration`，内容逐字不动。
3. `certificate_status` 补 `marker_scope: "certificate-only"`，补 `alignment` 的 `L0/L1/L2/L3` 四项；内容只能由该行既有字段改写，**禁止新增事实**。
4. 补 `protocol_slots`（`present` / `missing` 用该行既有 `certificate_status.missing` 重述，不新增需求）。
5. 补 `budget` 四件 `t/L/k/E`；无既有依据时填 `t: "open-ended（外部开放问题）"`、`L: "1 row"`、`k: "1"`、`E: "schema normalization only — no backend supplied"`，并在 history 注明此为结构补齐非新主张。
6. history 每条 `ts` → `timestamp`（键名归一，值不变）。
7. 追加一条 history 事件 `event: "schema_normalization"`，actor `registrar`，note 写明「结构归一；语义内容零改动」。

## 4. 验收（缺一不可）

1. 写前：`POST /git/blobs` 探针 **201**；顶层 `permissions` 不算证据。
2. 单批 commit `schema normalization for 0107-0116`＋0104 补事件可同批或分两 commit，须记录。
3. **钉死 checker 在 head 上全册 PASS**：`python checker/check_register_v03.py <remote-rows> --rulebook-tag v0.3-rulebook@<40hex>`，输出含 `CHECKER v0.3-MERGED DONE.` 且 exit 0；行数应为 130 顶层行（用户口径 129 待对齐）。
4. 记分牌正式重建＋Pages 刷新一个 commit 完成（不再用 `--probe` 的 FROZEN 假标记）。
5. 远端闸 `_remote_blob_gate.py` 常态 ALL_OK、注毒 CAUGHT；双实现 head 一致。
6. 完工汇报：每行 blob sha＋字节数＋当次远端树对撞结果。

## 5. 开工前置

- [ ] 新 PAT 探针 201（当前 `_pat_token.txt` 401 / `GH_TOKEN` 403 / connector 403；申请单已备）
- [x] 三主力仓 main 禁强推分支保护（agent 代点完成并读回：87423157 / 87423170 / 87423175，`allow_force_pushes=False`）
- [x] 长窗口缩回 7 天（C3 usage reconciliation 未 CONFIRMED，按规矩⑤自动缩回； PAT 申请单已按 7 天写）
- [ ] C3 weekly usage reconciliation 首次对账完成（automation 每周日 20:00；未到点，闸因此 FAIL，不伪造证据）
- [ ] GAP 选项 A 签字（用户本人；不阻塞本批，但同桌）

## 6. PAT 申请规格（标准工件节）

见 `docs/PAT-REQUEST-2026-12-05-REISSUE.md`：name `agent-math-ledger-repair-2026-12-05`；All repositories；Contents Read and write only；7 days至 2026-12-12；验收只信 `POST /git/blobs` 201；批次末撤销只信 401。
