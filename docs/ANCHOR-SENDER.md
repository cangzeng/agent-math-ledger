# 链侧发送器（`tools/anchor_sender.py`）

日期：2026-12-26  
基线：`agent-math-ledger` main `ec4b5f2`（本文件所在分支）

## 1. 边界

`tools/anchor.py` 仍是唯一的广播前闸门（I0–I6），不碰链、不碰钥、不联网。
`tools/anchor_sender.py` 是它后面的写侧：

- 发送前调用 `anchor.check`，要求 I0–I6 全部 PASS、条目仍为 `queued`、已等满 48h、actor 在 `sign_authorities` 内；
- RPC 取数之后、签名之前再问一次闸，防止取数期间出现取消或心跳过期；
- 签名在本地完成：secp256k1 + RFC 6979 + Keccak-256 + EIP-1559，纯标准库，无第三方依赖；
- 广播后轮询回执并回读交易，逐字段核对 `from` / `to` / `value=0` / `data=root` / `chainId` / `status=1`；
- 只有回读匹配后，才写 `data/anchors.json` 并把队列条目标成 `broadcast`；回读不匹配、RPC 报错或回执缺失时，队列与 `anchors.json` 都不动。
- 发送失败若返回网络错误但节点可能已收到，先按本地交易哈希 `eth_getTransactionByHash` 查；查不到则报 `broadcast outcome unknown`，不重发、不记账。

## 2. 载荷与签名

- 载荷：`anchor-set/v1` 的 `root`（32 字节）原样作为 EIP-1559 calldata，`value = 0`，`to` 取队列条目 `to`。
- 发送前重新从本地字节验证 `anchor-set`：任何条目字节、哈希或 root 不一致都拒签。
- 交易类型：EIP-1559（`0x02`）；网络表：Sepolia `11155111`、Base 主网 `8453`、本地 `31337`。
- 记录里显式写 `tx_type: eip-1559`、`signature_scheme: secp256k1`；`anchor.py` 的事件 `sig_alg: ed25519` 是队列事件标签，不是 EVM 交易签名算法，两者不混写。
- 私钥只从 `--key-file` 读，不读环境变量；stdout 不打印私钥或原始签名交易。`--raw-out` 只用于隔离测试，文件权限 `0600`。

## 3. 命令

```text
python tools/anchor_sender.py check --dir .anchor
python tools/anchor_sender.py dry-run --dir .anchor --id a1 --network sepolia \
    --from 0x... --root . --anchor-set data/anchor-set.json
python tools/anchor_sender.py dry-run --dir .anchor --id a1 --network sepolia \
    --key-file /path/to/test.key --root . --anchor-set data/anchor-set.json
python tools/anchor_sender.py broadcast --dir .anchor --id a1 \
    --network sepolia --key-file /path/to/key --root . \
    --anchor-set data/anchor-set.json --out data/anchors.json
python tools/anchor_sender.py selftest
```

`dry-run --offline` 不连 RPC、不签名，只出闸门结果、载荷和锚定集校验。
`dry-run` 默认不广播；即使给了 `--key-file` 也只算签名并校验恢复地址，不发交易。

## 4. `anchors.json` 记录格式

`schema = anchor-batches/v1`，`batches[]` 每条：

| 字段 | 含义 |
|---|---|
| `batch` / `root` / `anchor_set_entries` | 锚集批次、root、条目数 |
| `item_id` / `actor` | 对应 `anchor.py` 队列条目与签署 actor |
| `network` / `chain_id` | 网络名与链 id |
| `tx_hash` / `tx_type` / `signature_scheme` | 交易哈希、EIP-1559、secp256k1 |
| `from` / `to` / `value_wei` / `data` | 回读核对的交易字段 |
| `block_number` / `block_hash` / `gas_used` / `effective_gas_price` | 回执读数 |
| `status` | `success`（回执 status=1） |
| `timelock_hours_elapsed` / `recorded_at` | 时间锁实际等待与写入时刻 |

回读核验不通过时拒绝写入；同一交易哈希或同一 `item_id + batch` 重复记录拒绝。

## 5. 自测

`python tools/anchor_sender.py selftest` 当前 16/16：

- Keccak-256 空串与 `abc` 向量；
- 官方 EIP-155 示例逐字节匹配（同时验证 secp256k1、RFC 6979、RLP、Keccak、地址推导）；
- EIP-1559 签名/解码/恢复地址/低 s/确定性；
- 闸门拒绝：未满 48h、已取消、心跳过期；
- 锚集被改一字即拒绝；
- 模拟 RPC 全流程：发送、回执、回读、写 `anchors.json`、标记队列 broadcast；二次广播拒绝；
- 回读 calldata 不匹配：拒绝且不写队列、不写 `anchors.json`；
- 非法地址拒绝。

另用 `eth-account` 在临时目录独立复核：`0x11...11` 私钥、chain id 11155111、nonce 3、同字段的 EIP-1559 原始交易逐字节相同（`MATCH True`）。

## 6. 2026-12-26 Sepolia dry-run

- 队列：临时目录，`init 2026-12-26T00:00:00Z` → `add a1` → `heartbeat 2026-12-28T01:00:00Z`，`--now 2026-12-28T01:00:00Z` 跑闸。
- 闸门：I0–I6 全 PASS；`timelock_hours_elapsed=49.0`。
- 锚集：`data/anchor-set.json`，`batch=b01`，5 条，root `e5760bfc38e244116e8104942c098e4aaca8caac2ef986dd106788794c5c9191`。
- RPC：Sepolia 公共 RPC 实读 `eth_chainId=0xaa36a7`、`nonce=0`、`baseFeePerGas`、`eth_maxPriorityFeePerGas`、`eth_estimateGas`。
- 读数：`gas_limit=25814`（RPC estimate 低于固有 gas 21000+512，已按固有 gas 21512 取大后加 20% 缓冲）、`max_fee_per_gas=14044`、`max_priority_fee_per_gas=2`。
- 用临时随机测试私钥完成本地签名与恢复地址校验；**没有广播**，临时私钥与文件仅用于 dry-run。
- 边界：这证明发送器能对真实 Sepolia RPC 组包、过闸、签名；不证明有余额的地址能成功上链，也不证明主网路径已跑通。带余额的 Sepolia 真广播与主网仍等私钥、地址与 ETH 确认。

## 7. 仍未做

- 用有 Sepolia 余额的测试地址做一笔真实 `broadcast` 并回读（当前无余额、无私钥）。
- 主网 Base 的私钥取出、地址确认、ETH 入账、gas 上限确认（人工）。
- 第二批、死手心跳真 tx、继任干跑（按 `未来做.md` 排期）。