# PROGRAMS — 跨册引用容器索引

本页是 `programs/PROG-YYYY-NNNN.json` 的**唯一权威列表**。`program` 只引用既有册子里的行，
不是新结算状态，不产生闭合、credit、demand、官方分片、预约或 CP 定价；行级 `closure_allowed`
仍由各行原 gate 决定。规则正文见
[`docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md`](RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md)。

## 状态机

`PROPOSED → ACTIVE → SUSPENDED → CLOSED`（`SUSPENDED` 只能由登记人恢复为 `ACTIVE`）。
仅登记人可登记、激活、暂停、关闭；激活动作是登记人合并 PR，checker 与 bot 不自动改变状态。
`stop_loss` 只产生 `kill_eligible` 升级信号，永不自动关行或关 program。

## 已登记 program

| program_id | title | status | target | amendment | gate |
|---|---|---|---|---|---|
| `PROG-2026-0000` | 32阶 Costas 阵列攻坚（试点回封） | `ACTIVE` | `math:ROW-2026-0304` | `docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md` | `PC1–PC6 PASS` |
| `PROG-2026-0001` | A1′：F_3^8 cap set 目标 513 | `ACTIVE` | `math:ROW-2026-0398` | `docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md` | `PC1–PC6 PASS` |

## 候选说明

- `ROW-2026-0398`（A1′，`F_3^8` cap set，目标 513，既有纪录 512）已由
  `proposals/DRAFT-A1-prime-cap-set-f3-8.json` 登记为正式行；`PROG-2026-0001` 以该行
  为目标，`compute_rows` 为空（cap set 无官方分片 coverage 分母）。
- B1′（Schur S(6)，基线 `arXiv:2610.31362v1` 的 `[1,537]`，目标 538）仍为
  `proposals/DRAFT-B1-prime-schur-s6.json` 草稿，未登记正式行，不创建 program。
- RH 候选：只有 program 骨架可先作为 `PROPOSED` 讨论；第一里程碑是 RH 陈述的 Lean 形式化
  且公理集合包含于核心三，不是直接证明 RH。未登记目标行前不创建正式 program 文件。

## Schema 摘要（`aml-program/v1`）

```json
{
  "schema": "aml-program/v1",
  "program_id": "PROG-YYYY-NNNN",
  "title": "...",
  "status": "PROPOSED | ACTIVE | SUSPENDED | CLOSED",
  "target": {"row_id": "ROW-...", "ledger": "math | physics | falsification", "statement_sha256": "<64 hex>"},
  "demand_rows": ["..."],
  "prophecy_rows": ["FAL-..."],
  "compute_rows": ["ROW-..."],
  "decomposition_lane": "proposals/",
  "arbiter": {"fingerprint": null | "<64 hex>", "appointed_at": null | "<ts>", "term_days": 90, "revocable": true},
  "milestones": [{"gate": "...", "receipt_class": "..."}],
  "stop_loss": {
    "review_every_days": 14,
    "kill_if": [{"metric": "method_receipts", "window_days": 30, "op": "<", "threshold": 3}]
  },
  "registrar": {"registered_at": "<ts>", "amendment_ref": "docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md"}
}
```

### `target.statement_sha256` 派生规则

不写占位符，按以下顺序确定：

1. 若行中已有合法 64 位小写十六进制 `statement_sha256` 字段（`proposition_registration` 或顶层），直接采用；
2. 否则取 `proposition_registration.statement_en` 的 UTF-8 字节 SHA-256；
3. 若第 2 项缺失，依次回退到 `object_registration.statement_en`、`prophecy_statement`。

当前 `ROW-2026-0304` 无现成 `statement_sha256`，按第 2 项派生：
`proposition_registration.statement_en` 的 SHA-256 =
`3c52986ae7afc8e00f6311625382f074a165ecbb5b61c1cb7c31e50a1b3f25a0`。

### 行状态读取路径（PC2）

- math / physics：`certificate_status.state ∈ {VERIFIED, FALSIFIED, CLOSED}` 视为终态；
- falsification：`verdict_state ∈ {SURVIVED, FALSIFIED, CLOSED}` 视为终态；
- 状态为 `PROPOSED` 或 `ACTIVE` 时，所有被引用行必须存在且非终态；`SUSPENDED` / `CLOSED`
  只检查行存在（允许历史 program 的行后来到达终态）。

### FAL 窗口冻结谓词（PC3）

`ACTIVE` program 的每个 `prophecy_rows` 必须是 `FAL-*` 行，且 `frozen_window` 是对象并包含
非空字符串 `observation_window`、`registered_at`、`data_unblinding_at`；若行上显式给出布尔
`window_frozen`，`true` 亦视为满足。非 `ACTIVE` 状态跳过 PC3。

### Coverage 分母（PC4）

`compute_rows` 允许空数组；非空时每个条目必须是 math 行且存在可解析的
`docs/COMPUTE-<row_id>.md` 官方分片表（分母由官方分片数/阶乘给出）。当前仅
`ROW-2026-0304` 具备该文档。cap set / Schur / RH 等无分母的行留空 `compute_rows`。

### Stop-loss metric 注册表（PC6）

| metric | unit | 数据源 | 窗口语义 |
|---|---|---|---|
| `method_receipts` | count | `submissions/<row>/method-*/METHOD.md` | receipt `as_of_ts` 落在 `[now - window_days, now]` |
| `new_official_shards` | count | `docs/COMPUTE-<row>.md` 官方分片表 | 分片在 program `registered_at` 后、窗口内新增的合并记录数 |

`kill_if` 必须使用对象 `{metric, window_days, op, threshold}`；散文杀线在 PC1 被拒，未注册
metric 在 PC6 被拒。命中只产出 `kill_eligible=true` + 通知登记人，由登记人执行
`ACTIVE → SUSPENDED`。

## 仲裁人（P-2 / P-3 / P-4）

- 未任命：`arbiter.fingerprint` 与 `appointed_at` 均为 `null`，不阻塞登记。
- 任命后 PC5 在 `data/keys-registry.json` 中按 `fingerprint_sha256`（兼容旧字段 `fingerprint`）匹配 `status=active` 且 `sig_alg=ed25519` 的钥匙。
- 任命规则：`data/leaderboard.json` 的 `as_of` 快照上，program 相关行按
  verified receipt 数降序 → 首份收据时间升序 → 指纹字典序；登记人只能按规则任命或附理由拒绝；
  理由必须含快照 sha256；任期 90 天可撤销，均在 amendment 留痕。
- 权力边界：只对分解提案出独立 `STRONG` / `WEAK` / `REJECT` 意见（独立文档 + sha256），
  不进入确定性 `judge.json` 字节；不登记行、不验签、不闭行。
- 利益冲突（保守支）：提案目标空间 ∩ 仲裁人在本 program 内持有收据或有效预约的官方分片集合
  非空即冲突；`whole_space` 提案对持有任何收据的仲裁人一律回避，冲突意见无效。

## 机器检查

```bash
python3 tools/programs_check.py --selftest
python3 tools/programs_check.py --root . --program programs/PROG-2026-0000.json --json
# optional sibling roots when math repo is not beside the other ledgers:
#   --physics-root ../agent-physics-ledger --falsification-root ../falsification-ledger
```

Exit codes：`0` = PASS；`1` = PC1–PC6 REFUSED；`2` = PC0（不可读 / 非法 JSON）。
`--out path` 写出确定性 judge JSON（`aml-program-judge/v1`）。当前自测覆盖正例、PC1 schema/重复/
文件名/状态、PC2 pin/缺行/终态/跨册、PC3 冻结/未冻结/非 ACTIVE 跳过、PC4 缺分母/空列表、
PC5 未登记/活跃仲裁人、PC6 散文杀线/未知 metric/非法窗口/布尔阈值、PC0，共 25 例。