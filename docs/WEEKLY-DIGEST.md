# WEEKLY DIGEST — 2026-12-24

> 自动生成物：`python3 tools/weekly_digest.py . --days 7 --write`；不要手改。
> 窗口：2026-12-17T05:10:18Z → 2026-12-24T05:10:18Z；提交数：227；`rows/` 改动文件数：358。

## 入口（稳定链接）

- 三册统一入口：[docs/ENTRY.md](ENTRY.md)
- 三册机器索引：[feed/index.json](../feed/index.json)（generated_at `2026-12-24T02:15:24.674338+00:00`）

## 数学册当前快照（`tasks.json`）

- generated_at: `2026-12-24T04:28:10.579163+00:00`
- `admissible`: 10
- `admissible_strict`: 3
- `admissible_weak`: 7
- `artifact_open`: 115
- `artifact_stated`: 96
- `cards`: 366
- `derived_draft_slots`: 114
- `external_cards`: 151
- `external_deepmind_cards`: 100
- `external_illformed`: 0
- `external_parent_breaks`: 0
- `judgement`: 3
- `material_debt`: 138

## 三册聚合索引快照（`feed/index.json`）

- generated_at: `2026-12-24T02:15:24.674338+00:00`
- falsification: cards=35 · AWAITING_DATA=35
- math: cards=362 · ADMISSIBLE=10, ARTIFACT_OPEN=65, CLOSED=22, JUDGEMENT=3, MATERIAL_DEBT=186, NOT_A_TASK=76
- physics: cards=176 · ADMISSIBLE=25, CLOSED=7, MATERIAL_DEBT=19, NOT_A_TASK=125

## 数学册近期提交（227）

- `3f2c1da` 2026-12-24T12:39:46+08:00 cangzeng — Merge pull request #64: ROW-2026-0336 A1 classify QGB-02 equality cases for all widths
- `55b5d11` 2026-12-24T12:39:45+08:00 cangzeng — Merge pull request #63: ROW-2026-0336 restore Python 3.9 compatibility for finite census
- `f8e0eb6` 2026-12-24T04:28:10Z github-actions[bot] — derived: rebuild tasks.json from rows/ (generated, not hand-edited)
- `4f0e72b` 2026-12-24T12:27:30+08:00 cangzeng — Merge pull request #68: EXT-FC-0040 S1-only ARTIFACT_STATED (dual-track)
- `f2186f0` 2026-12-24T12:27:03+08:00 cangzeng — Merge pull request #55: ROW-2026-0222/AS-13 P1 static check (fixed LF hashes)
- `cd70867` 2026-12-24T12:26:38+08:00 cangzeng — Merge pull request #71: ROW-2026-0245 PC-03 bounded enumeration receipt
- `1f1f8dc` 2026-12-24T12:26:38+08:00 cangzeng — Merge pull request #72: keys register david8881818-2026-12-24
- `f6d26d6` 2026-12-24T12:01:21+08:00 cangzeng — Pin method_delta baselines to official registry; clarify reservation comments
- `0adde39` 2026-12-24T11:59:31+08:00 david8881818 — Merge branch 'main' into keyreg/2026-12-24
- `9403adc` 2026-12-24T11:55:03+08:00 david8881818 — keys: register david8881818-2026-12-24 (rebased onto main 78296aa3)
- `78296aa` 2026-12-24T03:50:04Z github-actions[bot] — register: auto-record method receipts and rebuild leaderboard
- `bcb2b53` 2026-12-24T11:49:51+08:00 hong9great — ROW-2026-0304: S00 1e9-step megacheckpoint method receipt (#70)
- `d3cbe92` 2026-12-24T11:47:20+08:00 david8881818 — keys: register david8881818-2026-12-24 (ed25519, control proof, 12 keys)
- `ea28dee` 2026-12-24T11:46:47+08:00 cangzeng — keep anchored constitution intact; pricing amendment stays separate
- `4cf807e` 2026-12-24T11:45:30+08:00 cangzeng — checkpoint pricing CP-1..CP-5 and method_delta lane
- `79ae21a` 2026-12-24T11:29:17+08:00 david8881818 — ROW-2026-0245: bounded exact enumeration receipt for PC-03 (n<=7, closure_allowed=false)
- `58b5766` 2026-12-24T10:18:17+08:00 cangzeng — Rebuild leaderboard after 50B intake (232.0 / 192.0; 5 actors)
- `27ea279` 2026-12-24T02:16:21Z github-actions[bot] — derived: rebuild tasks.json from rows/ (generated, not hand-edited)
- `4d0b2bd` 2026-12-24T10:15:46+08:00 cangzeng — Register 50 DeepMind math open problems (ROW-2026-0348..0397); A1'/B1' drafts and OPEN BOARD
- `ee689d3` 2026-12-24T09:51:05+08:00 oliver6661818 — add judge.json for costas T0 method receipt
- `24e14cc` 2026-12-24T09:50:49+08:00 oliver6661818 — add origin.json for costas T0 method receipt
- `953fe70` 2026-12-24T09:50:34+08:00 oliver6661818 — add method receipt ROW-2026-0304/method-costas-t0-selftest
- `9de5115` 2026-12-24T01:32:41Z github-actions[bot] — derived: rebuild tasks.json from rows/ (generated, not hand-edited)
- `485854f` 2026-12-24T01:32:27Z oliver6661818 — derived rebuild cards.json byte-exact
- `4c3e1cf` 2026-12-24T01:30:57Z oliver6661818 — derived rebuild pages/EXT-FC-0040.md byte-exact
- `e4b625d` 2026-12-24T01:30:41Z oliver6661818 — derived rebuild cards/EXT-FC-0040.json byte-exact
- `3da372b` 2026-12-24T01:03:17Z oliver6661818 — add lean-toolchain EXT-FC-0040
- `252f6e8` 2026-12-24T01:03:01Z oliver6661818 — add lakefile.lean EXT-FC-0040
- `7243d69` 2026-12-24T01:02:45Z oliver6661818 — add judge.json EXT-FC-0040
- `e06b26e` 2026-12-24T01:02:29Z oliver6661818 — add Statement.lean EXT-FC-0040
- `8272bbd` 2026-12-24T01:02:13Z oliver6661818 — add S1 artifact EXT-FC-0040 (dual-track)
- `cb8471f` 2026-12-24T01:01:35Z github-actions[bot] — derived: rebuild tasks.json from rows/ (generated, not hand-edited)
- `4a142a5` 2026-12-24T00:58:34Z github-actions[bot] — register: auto-record method receipts and rebuild leaderboard
- `48f1ed1` 2026-12-24T08:58:22+08:00 hong9great — ROW-2026-0304: S04 1e9-step checkpoint method receipt (#54)
- `19c11f9` 2026-12-24T00:55:38Z github-actions[bot] — register: auto-record method receipts and rebuild leaderboard
- `07b0a98` 2026-12-24T08:55:14+08:00 hong9great — ROW-2026-0304: S02 1e9-step extension checkpoint method receipt (#53)
- `83dd7dd` 2026-12-24T08:47:27+08:00 cangzeng — keys-registry: register david8881818-2026-12-23; rebuild leaderboard
- `d6b5fa9` 2026-12-24T00:45:29Z github-actions[bot] — register: auto-record method receipts and rebuild leaderboard
- `7097c6d` 2026-12-24T08:45:16+08:00 david8881818 — ROW-2026-0304: S05 reservation + budget checkpoint method receipt (#57)
- `54eb09e` 2026-12-24T00:31:47Z github-actions[bot] — register: auto-record method receipts and rebuild leaderboard
- … 187 more in `git log`
