# WEEKLY DIGEST — 2026-12-29

> 自动生成物：`python3 tools/weekly_digest.py . --days 7 --write`；不要手改。
> 窗口：2026-12-22T10:36:46Z → 2026-12-29T10:36:46Z；提交数：447；`rows/` 改动文件数：179。

## 入口（稳定链接）

- 三册统一入口：[docs/ENTRY.md](ENTRY.md)
- 三册机器索引：[feed/index.json](../feed/index.json)（generated_at `2026-12-29T06:38:01.993089+00:00`）

## 数学册当前快照（`tasks.json`）

- generated_at: `2026-12-29T06:46:40.783820+00:00`
- `admissible`: 16
- `admissible_strict`: 9
- `admissible_weak`: 7
- `artifact_open`: 227
- `artifact_stated`: 96
- `cards`: 485
- `derived_draft_slots`: 114
- `external_cards`: 151
- `external_deepmind_cards`: 100
- `external_illformed`: 0
- `external_parent_breaks`: 0
- `judgement`: 3
- `material_debt`: 139

## 三册聚合索引快照（`feed/index.json`）

- generated_at: `2026-12-29T06:38:01.993089+00:00`
- falsification: cards=35 · AWAITING_DATA=35
- math: cards=481 · ADMISSIBLE=16, ARTIFACT_OPEN=176, CLOSED=23, JUDGEMENT=3, MATERIAL_DEBT=187, NOT_A_TASK=76
- physics: cards=176 · ADMISSIBLE=18, CLOSED=14, MATERIAL_DEBT=19, NOT_A_TASK=125

## 数学册近期提交（447）

- `0d5c6a3` 2026-12-29T18:34:25+08:00 cangzeng — PR-D first cut: compete credit split (12+6) and PR-published derived outputs (#237)
- `c1e4ebe` 2026-12-29T18:13:05+08:00 cangzeng — Pin #129/#162 formalization drafts and record T2 credit (re-land) (#236)
- `c4eaab0` 2026-12-29T18:11:32+08:00 cangzeng — derived: stamp published-readings sidecar for #129/#162 credit PR
- `e7f715d` 2026-12-29T18:11:30+08:00 cangzeng — credit: pin #129/#162 formalization drafts and record T2 credit (re-land via PR)
- `1df939d` 2026-12-29T18:09:23+08:00 cangzeng — Revert direct-push credit commits cd6f1d6 and 51b07ee (GOV3 incident #233) (#234)
- `50730e5` 2026-12-29T18:03:32+08:00 cangzeng — derived: stamp progress-board sidecar for revert branch
- `0666626` 2026-12-29T18:03:31+08:00 cangzeng — derived: rebuild progress board from merged proposals on revert branch
- `2a7262d` 2026-12-29T17:57:40+08:00 cangzeng — Revert "credit: pin #129/#162 formalization drafts and record T2 credit; rebuild derived views"
- `054e645` 2026-12-29T17:57:40+08:00 cangzeng — Revert "derived: stamp published-readings sidecar after #129/#162 credit update"
- `cd6f1d6` 2026-12-29T17:55:45+08:00 cangzeng — derived: stamp published-readings sidecar after #129/#162 credit update
- `51b07ee` 2026-12-29T17:55:30+08:00 cangzeng — credit: pin #129/#162 formalization drafts and record T2 credit; rebuild derived views
- `596f916` 2026-12-29T09:52:29Z github-actions[bot] — derived: rebuild exception snapshot from pinned inputs
- `2aa215c` 2026-12-29T17:52:09+08:00 cangzeng — Merge pull request #162 from tinitbig/t2-0204-t1-flow-tinitbig-20261227
- `dc18722` 2026-12-29T09:50:57Z github-actions[bot] — derived: rebuild exception snapshot from pinned inputs
- `30173f6` 2026-12-29T17:50:32+08:00 cangzeng — Merge pull request #129 from oliver6661818/d2-multicase-envbind-oliver
- `271768f` 2026-12-29T09:39:14Z github-actions[bot] — derived: rebuild exception snapshot from pinned inputs
- `0780315` 2026-12-29T16:46:51+08:00 cangzeng — Merge pull request #232 from cangzeng/registrar/rename-layered-registrars-20261229
- `866dcb3` 2026-12-29T16:42:35+08:00 cangzeng — docs: rename draft to layered registrars and mark ratio unvalidated
- `c30e9c8` 2026-12-29T16:23:14+08:00 cangzeng — Merge pull request #231 from cangzeng/registrar/registrar-pyramid-draft-20261229
- `052d8d1` 2026-12-29T16:19:41+08:00 cangzeng — docs: add non-binding registrar pyramid draft
- `29a6039` 2026-12-29T06:46:41Z github-actions[bot] — derived: rebuild tasks.json and sidecar manifest (generated, not hand-edited)
- `3a63c42` 2026-12-29T14:46:29+08:00 cangzeng — Merge pull request #230 from cangzeng/registrar/boundary-sieve-g-intake-20261229
- `c830a03` 2026-12-29T14:44:50+08:00 cangzeng — Update starter selftest totals for 436 entries
- `129e581` 2026-12-29T14:43:27+08:00 cangzeng — Refresh leaderboard and published readings after intake
- `0658924` 2026-12-29T14:40:32+08:00 cangzeng — Register 4 Boundary Sieve G open items and regenerate work orders
- `a5cefa7` 2026-12-29T13:36:58+08:00 cangzeng — Merge pull request #229 from cangzeng/registrar/pr-195-halting-close-20261229
- `1619c29` 2026-12-29T13:34:53+08:00 cangzeng — PR-195: close stale halting certificate with merge link
- `ee37c1a` 2026-12-29T13:10:24+08:00 cangzeng — Merge pull request #228 from cangzeng/registrar/pr-a-readout-schemes-20261229
- `fe7748a` 2026-12-29T13:06:43+08:00 cangzeng — PR-A: halting poison samples open items
- `f89684c` 2026-12-29T13:06:17+08:00 cangzeng — PR-A: record regenerated status reading and reseal manifest
- `2561ef5` 2026-12-29T13:06:01+08:00 cangzeng — PR-A: readout-schemes registry and debt-knot conservation baseline
- `4b53739` 2026-12-29T12:40:17+08:00 cangzeng — Merge pull request #227 from tinitbig/wo-049-ext-oeis-0007-s1-tinitbig-v2-20261229
- `6e836c9` 2026-12-29T12:34:40+08:00 tinitbig — Statement.lean: A000079 closed form (tinitbig, byte-identical to #202)
- `28b891e` 2026-12-29T12:31:04+08:00 cangzeng — Merge pull request #214 from tinitbig/first-comment-sop-tinitbig-20261228
- `f330aca` 2026-12-29T12:30:33+08:00 cangzeng — Merge pull request #226 from cangzeng/front-door-v3-status-sidecar-20261229
- `d036aab` 2026-12-29T12:28:54+08:00 tinitbig — origin.json: add task_id (tinitbig, per registrar diagnosis)
- `9a4969d` 2026-12-29T12:28:40+08:00 cangzeng — chore: record status.json reading and reseal manifest
- `8497923` 2026-12-29T12:28:21+08:00 cangzeng — chore: regenerate status.json with generated_at (front-door v3)
- `3735924` 2026-12-29T12:27:32+08:00 cangzeng — Merge pull request #213 from tinitbig/front-door-v3-published-readings-tinitbig-20261228
- `79b3802` 2026-12-29T12:15:57+08:00 cangzeng — Merge pull request #224 from tinitbig/boundary-ledger-prism-kestrel-tinitbig-20261229
- … 407 more in `git log`
