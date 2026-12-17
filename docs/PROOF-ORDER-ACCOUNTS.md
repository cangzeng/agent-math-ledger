# 证明次序两账分类施工记录（v0.4 增量）

来源文件：`data/proof-order-accounts.json`（schema `proof-order-accounts/v1`）。
生成器 `tools/make_tasks.py` 与 `tools/make_feed.py` 读取该文件的 `accounts`，按 `task_id` / `card_id` 覆盖 `strength_account` 与 `width_class`；没有收录的卡继续保留 `UNMEASURED`，不猜填。

## 已做批次

### Batch 1（2026-12-17）：16 张 `ADMISSIBLE` 卡的 `strength_account`

- 范围：当前 `tasks.json` 中状态为 `ADMISSIBLE` 的全部 16 张卡。
- 赋值：`strength_class = "computable"`。
- 依据：每张卡都有 `closure_admissible=true`、`pinned_command` 与有限复算/枚举/文本核对命令（见 `data/proof-order-accounts.json` 的逐卡 `basis`）。
- 结果：`tasks.json` 250 卡中 `computable` 16、`UNMEASURED` 234；feed math 223 卡中 `computable` 16、`UNMEASURED` 207；physics 47 与 falsification 13 不受影响，仍为 `UNMEASURED`。
- 门禁：`audit_feed` 0 违规、`feed_check` 0 问题、`guardedness_audit` PASS、`rules_lint` 0 错误；`ADMISSIBLE=16` 未变。

## 未做与下一步

- `width_class` 当前仍为 250/250 `null`。按 v0.4 草案，只有 `external/` 与恒等式形卡族必填，其余 `null` 表示不适用；下一步按族处理 51 张 external OEIS 卡，不把其余 199 张的 `null` 当成欠账。
- 其余 234 张 `strength_account` 保持 `UNMEASURED`；下一批按来源卷宗逐卡赋码，优先处理有明确复杂度/构造层级证据的卡。

## 纪律

1. 只收有 `basis` 的赋值；没有证据就不进 `accounts`，保持 `UNMEASURED`。
2. `strength_account` 与 `width_class` 永不合成单一难度分；分类只是各账的读数。
3. 改源数据后必须重跑 `make_tasks.py`、`make_feed.py`，不手改生成物。