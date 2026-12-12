# planted 行典范向量表 PT-01..PT-33 — 草案

状态：**已评审通过，2026-12-12 登记处签字。** 内容未改一字，只换了状态行。落仓不等于生效：v0.4 定稿时按本文件的条款号吸收，v0.3 的读数在定稿前一律不动。
评审记录：`docs/REVIEW-B3-2026-12-12.md`。
起草日 2026-12-12。（评审 2026-12-12）

## 为什么要有这张表

"33/33 注毒反测通过"是一个数字，不是一个证明。没有登记表，这个数字无法被外部复核：
别人不知道哪 33 条、每条注入什么毒、期望的拒绝理由是什么。表把数字变成可抽查的清单。

## 1. 注册表结构

每行四列：

| 编号 | planted 行号 | 毒测类型 | 期望拒绝原因 |
|---|---|---|---|
| PT-01 | PLANTED-0001 | empty-reference | `reference target does not exist` |
| PT-02 | PLANTED-0002 | schema-break | `missing required field: certificate_status` |
| PT-03 | PLANTED-0003 | hash-mismatch | `trace_sha256 is not 64 hex` |
| … | … | … | … |
| PT-33 | PLANTED-0033 | … | … |

## 2. 毒测类型分类（草案，按实际实现归并）

| 类 | 含义 | 覆盖编号 |
|---|---|---|
| empty-reference | 引用指向不存在的对象 | 待填 |
| schema-break | 必填字段缺失或类型错 | 待填 |
| hash-mismatch | 哈希长度/字符集/值不符 | 待填 |
| state-illegal | 状态跃迁不合法（如 SUSPENDED→FALSIFIED 跳步） | 待填 |
| self-dealing | 证书 actor 与 owner 同体 | 待填 |
| overwrite-closed | 试图覆盖已闭合行 | 待填 |
| null-coercion | 空缺字段被当 0 参与计数 | 待填 |
| duplicate-id | 行号重复 | 待填 |

编号到类的映射在落仓前必须逐条填实，不能留"待填"。**这张表的完成标准是
抽查任意 3 个编号，能秒级定位到行和拒绝原因。**

## 3. 引用纪律（成文一句话）

> 凡引用反例或边界样例，必须引用 PT 编号；禁止"随机命中""某次采样"这类表述。

理由：不可编号的证据无法被第二个复核者重现，等于没有证据。

## 4. 对账锚

`33/33 通过` 的验证记录必须锚到**首次跑通的那个 commit**，并在表头写：

```
verified_at: <commit sha>
verified_by: <命令原文>
result: 33/33 caught
```

没有锚的"33/33"是自述，不是读数。

## 验收

- 33 行齐全，无"待填"；
- 抽查 3 个编号能秒级定位到行号与拒绝原因；
- `verified_at` 锚到一个真实 commit；
- planted 行本体逐字节未改（用 sha256 前后对比证明）。
