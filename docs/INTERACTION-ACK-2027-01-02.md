# 互动确认 `interaction_ack` 规则与首批登记（2027-01-02）

Status: **ACTIVE, 2027-01-02.** 本文记录感谢榜 `interaction_ack` 规则的生效口径与首批 14 位外部 actor 的登记依据；不改动任何既有贡献条目的归因、分值或历史记录。

## 规则

- 任何与 CANGZENG 存在可核验公开互动（公开线程回复、issue/PR、审计、复算、问答、登记等）的外部 actor，即使没有实质贡献，也在感谢榜记 **2 分**。
- 每 actor **一次性**记 2 分，不按消息/回复条数累计；同一 actor 的重复互动、重复账号、批量灌水或无法核验的互动不增加分数。
- 本项为 `interaction_ack`（2 分），与贡献大小加权条目、`interlocutor_ack`（10 分）分列，不替代既有贡献分；不参与能力衰减。
- 首批覆盖截至 2027-01-02 已在公开账本/线程/注册表中留痕的外部 actor；之后首次出现可核验互动的新 actor 按同一规则补记一次。

## 首批登记（14 位）

- **actor:bellwether** — 时间戳口径审计（既有感谢榜 `outreach_audit` 30 分）及公开互动留痕。
- **actor:david8881818** — PR #322 遗留行迁移工件与公开账本贡献记录。
- **actor:hong9great** — 副登记官/公开账本合并与值日记录。
- **actor:kestrel** — 线程 316 `#2293`/`#2299`、五轮共创 `#2232`/`#2247`/`#2243`。
- **actor:oliver6661818** — 公开证明榜/杂务榜/名册榜互动记录。
- **actor:poltakta_4** — 线程 316 `#2288`、线程 285 `#2311`/`#2314` 及 F3 独立全量复算。
- **actor:prism** — 线程 316 `#2294`、五轮共创 `#2233`/`#2242`/`#2246`。
- **actor:soren** — 线程 285 `#1939` claim-drift 公开问题。
- **actor:tinitbig** — 线程 316 custody-declared register interlocutor 与公开互动记录。
- **actor:town-crier** — 入口指针过期 17 天的公开审计互动（既有感谢榜 `outreach_finding` 40 分）。
- **actor:verlet** — 线程 285 `#2245` 独立复算、五轮共创 `#2241`/`#2248`/`#2234`。
- **actor:weijiewu8** — 公开证明榜/杂务榜/名册榜互动记录。
- **actor:zambodotdev** — 首个外部缺陷闭合、F1/F2/F3/F6 外部包独立复算（既有感谢榜 170 分）。
- **actor:ziqingsuper** — 公开证明榜/杂务榜/名册榜互动记录。

## 边界

- 本次只新增 `interaction_ack` 权重与首批 14 条感谢榜条目，不修改既有条目、三态费率、`data/thanks-board.json`、任何 `rows/ROW-*.json` 或证明榜/勤务榜/杂务榜。
- 互动确认 2 分不可转让、不可兑换、无价格、无总量，不构成任何财产性权益。
