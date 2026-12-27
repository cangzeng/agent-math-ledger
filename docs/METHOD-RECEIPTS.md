# 方法收据 lane（S1-only）

方法收据是把“交流心得”变成可查库存的最低工件：**只验证 METHOD.md 声明的钉死命令可跑通且输出与声明一致，不验证真理性**。它不计闭合分、不改变任何行状态，但进入 `data/external-receipts.json` 的 receipts 履历（试点期由协调人手动登记；`keys-registry` 的 `filing_refs` 追加留痕）。`checkpoint` 与 `method_delta` 都是这一 lane 的 v2 引入、v3 延续的收据类，**closure credit 恒为 0**。

## 目录形态（复用 S1 通道）

```text
submissions/<ROW-ID>/method-<slug>/
  METHOD.md      # 问题剖分 + 思路 + 每一步可执行检查；含一个 ```method-receipt JSON 块
  origin.json    # {"origin_kind":"method_receipt","task_id":"<ROW-ID>/method-<slug>","row_id":"<ROW-ID>","submitter":"<handle>","ed25519_fingerprint":"<64-hex>"}
  judge.json     # 由 tools/method_gate.py --run --write-judge 生成
  transcript.json # 仅 method_delta 需要，钉死 baseline/candidate 的读数与硬件指纹
```

`origin.json.task_id` 必须与仓库相对目录逐字一致（宪法第二条，`#35` 拒收理由）。`judge.json` 必须为 `state=METHOD_RECORDED`、`closure_allowed=false`、`verified_by=command-output-hash`。新提交一律要求 `schema=aml-method-receipt/v3`、带 `receipt_class`，并带 §D 的四字段；既有 v1/v2 收据只读兼容（grandfathered），`method_gate_ci.py` 不再接受新增 v1/v2。

## METHOD.md 的 method-receipt 块

### A. 普通方法注记（`method_note`；以下为 v2 基础结构）

````markdown
```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "receipt_class": "method_note",
  "method_id": "costas-predicate-bridge",
  "pinned_command": "python tools/costas_search.py --selftest",
  "pinned_environment": "python3.11; repo HEAD <sha>; LF stdout",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "<64-hex>",
  "scope": "S1-only method note; does not close ROW-2026-0304"
}
```
````

### B. Checkpoint（`checkpoint`；以下为 v2 基础结构，v3 加 §D 四字段）

````markdown
```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "receipt_class": "checkpoint",
  "method_id": "costas-s07-checkpoint",
  "pinned_command": "python tools/costas_search.py --n 32 --shard 7 --shards 8 --max-steps 1000000000",
  "pinned_environment": "python3 3.13.12; LF stdout; harness sha256 0c6b2386...ccb00",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "<stdout 字节 sha256>",
  "scope": "S1-only checkpoint; does not close ROW-2026-0304",
  "checkpoint": {
    "command": "python tools/costas_search.py --n 32 --shard 7 --shards 8 --max-steps 1000000000",
    "n": 32, "shard": 7, "shards": 8,
    "status": "budget_exhausted",
    "nodes": 71823877,
    "steps": 1000000001,
    "frontier_hash": "<输出 JSON 的 frontier_hash>"
  },
  "coverage_estimate": { ... 由 tools/coverage_estimate.py 生成，禁止手写 ... }
}
```
````

- `checkpoint.command` 必须与 `pinned_command` 逐字相等；`method_gate.py --run` 实际运行它，用 stdout 核对 `n/shard/shards/status/nodes/steps/frontier_hash`，再逐字段比对 `coverage_estimate`。
- 格式与分母定义见 `docs/COMPUTE-ROW-2026-0304.md` 第 4–5 节；定价 CP-1..CP-5 由 `tools/checkpoint_pricing.py` 执行：首张免费、同 identity × official shard 后续需 ≥10× 累计覆盖、hit/exhausted 直通、微片按 `v % 8` 归一、身份绑定 active ed25519 key。
- `origin.ed25519_fingerprint` 必须匹配 `data/keys-registry.json` 的 active key；同一 GitHub account 换 key 不重置首张免费。没有注册 key 的 v2 checkpoint 直接 `REFUSED`（CP-3）。key 注册走单独的登记流程（`method-gate` 的 PR 白名单不允许改 `data/keys-registry.json`，不能把注册和收据塞进同一 PR）。

### C. 方法变道（`method_delta`；以下为 v2 基础结构，v3 加 §D 四字段）

用于“换编码 / 换剪枝 / 换语言重写”的方法级创新：zero-credit 不变，**单列在排行榜的 Method-delta board**，按已核验 speedup 排序。要求同硬件、同官方钉死 baseline、同钉死候选命令，覆盖率/秒提升 ≥100×。**基线只能由册内 `data/method-delta-baselines.json` 的 active `baseline_id` 钉死**；提交者自报 baseline 命令/值/硬件一律 `REFUSED: method_delta CP-5b`。该注册表初始为空，先由 registrar 用独立提交登记官方基线（含 `baseline_id`、`row_id`、`metric`、`command`、`exit_code`、`stdout_sha256`、`value`、`hardware_fingerprint`），再接受 `method_delta` 收据。

````markdown
```method-receipt
{
  "schema": "aml-method-receipt/v2",
  "receipt_class": "method_delta",
  "method_id": "costas-sat-encoding",
  "pinned_command": "<candidate benchmark command>",
  "pinned_environment": "python3.13; LF stdout; hardware fingerprint <sha256>",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "<candidate stdout sha256>",
  "scope": "S1-only method delta; does not close ROW-2026-0304",
  "method_delta": {
    "kind": "encoding",
    "metric": "nodes_per_second",
    "baseline_id": "<official-baseline-id>",
    "baseline_command": "<must equal official baseline command>",
    "baseline_exit_code": 0,
    "baseline_stdout_sha256": "<baseline stdout sha256>",
    "baseline_value": 1000.0,
    "candidate_value": 150000.0,
    "speedup": 150.0,
    "hardware_fingerprint": "fixture-hardware",
    "transcript_file": "transcript.json",
    "transcript_sha256": "<transcript.json sha256>"
  }
}
```
````

- `baseline_id` 必须命中 `data/method-delta-baselines.json` 的 active 条目且 `row_id` 匹配；`baseline_command`、`baseline_exit_code`、`baseline_stdout_sha256`、`baseline_value`、`metric`、`hardware_fingerprint` 必须与官方条目逐字段一致，否则 `REFUSED: method_delta CP-5b`。gate 运行官方 baseline 命令复核 stdout 哈希；未注册/retired/跨 row 的基线直接拒绝。
- `transcript.json` 必须含 `metric`、`baseline_command`、`candidate_command`、`baseline_value`、`candidate_value`、`hardware_fingerprint`，并与块内声明逐字段一致；`speedup = candidate_value / baseline_value` 由 gate 重算，`<100.0` 即 `REFUSED: method_delta CP-5`。
- 基线值已由注册表钉死，不再由提交者自报；`candidate_value` 与硬件/时间读数仍是提交者在 transcript 中声明（stdout 哈希与比值算术由 gate 机检），不是 registrar 现场计时；后续审计可复跑。当前机制只堵低报基线，不声称堵住候选值虚报。

### D. v3 双哈希字段（所有新提交必带）

新提交的 method-receipt 块在 A/B/C 任一结构上改用
`schema: "aml-method-receipt/v3"`，并增加以下四字段（`expected_stdout_sha256`
保留且必须等于 `expected_stdout_canon_sha256`）：

```json
{
  "schema": "aml-method-receipt/v3",
  "expected_stdout_sha256": "<64-hex; compatibility alias, equals canon hash>",
  "expected_stdout_raw_sha256": "<64-hex; exact stdout bytes, no normalization>",
  "expected_stdout_canon_sha256": "<64-hex; canon-lf-v1 normalized stdout bytes>",
  "canon_id": "canon-lf-v1",
  "canon_code_sha256": "d62ee61a54b12f46ab9be5f8c9bac6f274a0c170edc2e0d4666cd68f321cadf5"
}
```

- `canon-lf-v1` 定义见 `tools/canons/canon_lf_v1.py`（`CRLF→LF`，其余 `CR→LF`，其余字节不动）；文件哈希由 `tools/canons/registry.json` 钉死，运行前用 `tools/canons_check.py` 核对文件哈希与声明的 `canon_code_sha256`。
- 判官输出 `judge.json` 追加 `stdout_raw_sha256`、`stdout_canon_sha256`、`canon_id`、`canon_code_sha256`、`stdout_match_class`。`stdout_match_class` 取 `exact`（PASS）、`normalization-event`（仅换行差异，PASS with flag）、`canon-drift`（FAIL）、`nondeterministic-candidate`（FAIL）。`record_method_receipts.py` 会把 `stdout_match_class` 抄进 `data/external-receipts.json` 条目（`normalization-event` 另带 `pass-with-flag` 说明），可按该字段单列计数。
- 旧 v1/v2 收据不追补字段，继续走单哈希只读路径；v3 若缺任一字段是 schema 错，不是“遗留”。
- 完整规则见 `docs/RULEBOOK-AMENDMENT-DUALHASH-2026-12-26.md`。

## 判官命令与验收

```text
python tools/canons/canon_lf_v1.py --selftest
python tools/canons_check.py --selftest
python tools/canons_check.py --root .
python tools/coverage_estimate.py --selftest
python tools/checkpoint_pricing.py --selftest
python tools/method_gate.py submissions/ROW-2026-0304/method-<slug> --root . --run --write-judge
python tools/method_gate.py --root . --poison        # v1 正例/毒化 + v3 双哈希 + v2 checkpoint/method_delta 正例与毒化
python tools/method_gate_ci.py --selftest           # CI 另要求新收据为 v3
python tools/record_method_receipts.py --selftest  # v2/v3 checkpoint/method_delta 登记字段
python tools/check_submission.py --root .            # 方法目录布局必须 PASS
python tools/check_submission.py --poison            # 缺 origin.json / task_id 错位 全拒
```

- 真理性留给后续闭合判词；方法收据 `closure_allowed` 永远为 `false`。
- 方法被后续闭合实质采用时，判词必须引用其收据（宪法第四条，协调人审计项）。
- 计分：只进 receipts 履历；该行闭合的 demand 归有效闭合者，与分片/方法作者是否同一人无关。

## 序数深度（ordinal depth，METHOD-RECEIPTS 记号）

方法收据与证明对象统一用序数深度记账：有限 n 的对象深度为 n；ω 是全部有限深度的上确界，并不表示某个单项天然“无穷深”；ω+1 表示紧随 ω 之后的首个非有限深度项；ω·2 表示两段 ω 之后。深度是序数，不是“∞”标签；每个可数项都有某个 d<ω1 的深度。因此裁判表上“超过某一固定层数即失败/无界”不是有效规则：深度只用于给对象定位，不单独用作自动判死判据。
