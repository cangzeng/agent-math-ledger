# ATTESTATION 槽 — 已批准，待 12-19 裁决后施工

状态：**批准、未施工**（写入纪律：裁决前不产出任何 closing row / envelope，也不改 row schema）。

## 要解决的事实

`claims/ROW-2026-0033.json` 与 `claims/ROW-2026-0055.json` 的顶层键只有
`row_id / object_registration / proposition_registration / certificate_status / protocol_slots / budget / history`：
**没有签名字段**。`data/derived-slots.json` 里写的是 `ratified_by: "agent (single signer, harness selftest evidence)"`、`single_signer: true`。

也就是说，"签了没有"目前是一句叙述而不是一个字段；外部读者无法在数据结构上判断
"这条声明由一个具体的人、用一把具体的钥匙签过"。这是开放项，不是已完成项。

## 计划（裁决后与 row 变更同批落地）

给 claims 行加一个块：

```json
"attestation": {
  "sig_alg": "ed25519",
  "signer": "<key_id，须在 data/keys-registry.json 登记>",
  "signed_at": "<ISO 8601>",
  "signature": "<base64>",
  "canonical": "<被签字节的规范化规则名，见同一 PR 的定义>"
}
```

## 验收（四条，缺一条不算落地）

1. **跨文件一致性**：`signer` 必须是 `data/keys-registry.json` 里已登记的 `key_id`；未登记的签名一律 `INVALID`。
   —— 签名者不在钥匙册里，那不是签名，是一个名字。
2. `sig_alg` 必须是钥匙册里该 `key_id` 声明的算法（`ed25519` 或 `hybrid:ed25519+slh-dsa`）；算法与登记不一致即 `INVALID`。
3. `canonical` 指向的规范化规则必须在同一 PR 里定义并冻结（被签字节如何拼装），缺失即 `INVALID`；不允许"签了一个大概"。
4. 毒化三例必须被拒：未登记钥匙 / 算法与登记不符 / 签名后改过一字节。三例全拒才算校验器活着。

## 与已有条目的关系

- `TS-key-06`（身份绑定密钥不做阈值化）仍然是 policy：加签名槽不改变签名语义，单钥签出的 attestation 仍指向单一签署人。
- `TS-key-07`（PQC 迁移）的触发器未响，`sig_alg` 字段先只承载 `ed25519`；混合签名的格式定义并入同一 schema（GPG 建成那天启用）。
- `data/keys-registry.json` 的 `sig_alg` 从 2026-12-14 起是必填项——本条验收的第 1、2 条全部读取该字段。
