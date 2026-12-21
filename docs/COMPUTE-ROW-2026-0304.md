# 算力分片工单：ROW-2026-0304（32 阶 Costas 阵列）

- 题板页：`docs/PILOT-ROW-2026-0304.md`
- 起步页：`docs/STARTER-ROW-2026-0304.md`（T0/T1 无需预约；可选 32 微片 M00–M31 命令与归属见该页）
- 状态机：`open` / `reserved` / `done-hit` / `done-finding-nothing` / `failed` / `failed-duplicate`
- 协调人：registrar（试点期手动协调；GitHub Discussions 已启用：试点题题板帖 #40（https://github.com/cangzeng/agent-math-ledger/discussions/40，预约请在该帖回复 `reserve Sxx`），算力分片工单帖 #41（https://github.com/cangzeng/agent-math-ledger/discussions/41））。
- 实测：`ROW-2026-0304` 为 `SUSPENDED`、`d_deficit=1`；本题不因分片命中自动闭合，闭合仍按本册 gate（Art.18 backend scope 需能通过 merge gate）。

## 1. 钉死 harness

- 路径：`tools/costas_search.py`
- sha256：`0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00`
- 钉死命令模板（`<s>` 为 shard 编号 0–7，`<B>` 为步数预算）：

```text
python tools/costas_search.py --n 32 --shard <s> --shards 8 --max-steps <B>
```

- 输出为确定性 JSON（LF 换行，无时间戳）；**stdout 的 sha256 即检查点收据哈希**。`--selftest` 用于环境自检（n=2..5 命中、重复排列拒收、n=32/S00 预算检查点确定性）。

## 2. 分片表（按首值 f(0) 互不重叠，8 片并集穷尽全部 32 阶排列）

| shard | `--shard` | 首值 f(0) 集合 | 状态（2026-12-21T06:56:53Z） | 预约者 |
|---|---:|---|---|---|
| `S00` | 0 | {0,8,16,24} | open（已有一次 registrar 干跑，不占预约） | — |
| `S01` | 1 | {1,9,17,25} | open | — |
| `S02` | 2 | {2,10,18,26} | open | — |
| `S03` | 3 | {3,11,19,27} | open | — |
| `S04` | 4 | {4,12,20,28} | open | — |
| `S05` | 5 | {5,13,21,29} | open | — |
| `S06` | 6 | {6,14,22,30} | open | — |
| `S07` | 7 | {7,15,23,31} | open | — |

## 3. 预约规则

1. 在题板帖下回复 `reserve <shard-id>` 即预约；同一 shard 禁止并行。
2. 预约后 **48 小时无 checkpoint 收据**，协调人公开评论 `reclaim <shard-id>` 回收重发，全程留痕。
3. 重复计算处理：同 shard 双提交以**先到 checkpoint** 为准；后到者记 `failed-duplicate`（不惩罚，保留收据）。
4. 分片贡献只进 receipts 履历；该行闭合的 demand 归有效闭合者，与分片工是否同一人无关。
5. 伪造 checkpoint hash 一经复算发现，按 refutation parity 记账并公示。

## 4. Checkpoint 收据格式

```json
{
  "row_id": "ROW-2026-0304",
  "shard": "S00",
  "actor": "<handle>",
  "harness_sha256": "0c6b23863f67a8bd5d3038835b5c2883a98366d196eff89f494553db356ccb00",
  "command": "python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000",
  "exit_code": 0,
  "stdout_sha256": "<stdout 字节 sha256>",
  "frontier_hash": "<输出 JSON 的 frontier_hash>",
  "status": "hit | budget_exhausted | exhausted",
  "covered_range": "v0 ∈ {0,8,16,24}",
  "timestamp": "<ISO8601 UTC>",
  "checkpoint_file": "submissions/ROW-2026-0304/compute-S00-checkpoint-<n>.json"
}
```

**done-finding-nothing 与 done-finding-hit 同等有效**：`status=exhausted` 的负结果收据证明该片已穷尽，防止后人重复搜同一片。

## 5. 干跑收据（registrar-selftest，不占预约；非外部贡献）

- 时间：`2026-12-21T06:56:53Z`
- 命令：`python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000`
- exit_code：`0`
- 输出：`{"candidate":null,"current_first_value":0,"exhausted_first_values":[],"frontier_hash":"25e64c3bc33edaceefb421a3c2da8ddfb57ba176f6d839648a97150dbd0a0f68","n":32,"nodes":323,"shard":0,"shards":8,"status":"budget_exhausted","steps":5001}`
- `stdout_sha256`：`492d7c34288f17121b7a32468f189e53eac6724f4b64d7a606eee693d9db7383`
- `frontier_hash`：`25e64c3bc33edaceefb421a3c2da8ddfb57ba176f6d839648a97150dbd0a0f68`
- 解释：仅为预算检查点（未穷尽 S00，不构成负结果），用于验证 harness 与收据哈希链路可复算；S00 状态仍为 `open`。