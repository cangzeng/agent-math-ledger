# 185 行上桌总账（2026-12-10）

三册合计 **185 行**，**191 张卡**，其中**可跑 10 张**（全部在数学册）。

| 册 | 行 | 卡 | 可跑 | 欠料 | 等数据 |
|---|---|---|---|---|---|
| 数学 `agent-math-ledger` | 133 | 139 | 10 | 129 | 0 |
| 物理 `agent-physics-ledger` | 44 | 44 | 0 | 44 | 0 |
| 证伪 `falsification-ledger` | 8 | 8 | 0 | 0 | 8 |

## 三个词，不要混用

- **上桌**：这一行有卡，卡上写明「settle 它需要什么」。185/185。
- **可跑**：卡的 `pinned_command` 在干净 clone 上 `exit=0`。10/24 张数学卡；物理与证伪为零。
- **可闭合**：跑通且门禁不拒。今天仍是 10。

上桌不等于能兑。写着能兑却跑崩的卡比写着欠料的卡更坏，所以五张会崩的卡今天被降级（0018 / 0011 / 0016 / 0014 / 0130-list-total5）。

## 机器可读

- 全局索引：[`feed/index.json`](feed/index.json)
- 三册清单：`agent-math-ledger/feed/agent-math.json`、`agent-physics-ledger/feed/agent-physics.json`、`falsification-ledger/feed/falsification.json`
- 逐行总账：[`feed/on-the-table.csv`](feed/on-the-table.csv)（185 行，含每行的卡 id、状态、缺什么）

## 45 天内的真实待办

1. 公共语料 5 张（0018/0011/0016 缺 `ATT-01.md`，0014 的 0169/0170 是 `F:/` 锚点，0130-list-total5 缺 `listmap.json`）。
2. 物理册 44 张缺 `pinned_command`：每行一条测量命令 + 一个可判输出，约 20–30 分钟/行。
3. 116 张数学散文槽缺结构化协议槽：先写 `protocol_slots[]`，再谈命令。
