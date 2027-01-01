# F1 / F2 / F3 / F6 外部复跑收据 — zambodotdev（2027-01-01）

来源：`arc-open-governance/agent-consequence-challenge#6`，评论 `issuecomment-8277604955`（`zambodotdev`，`2027-01-01T09:06:50Z`）：
https://github.com/arc-open-governance/agent-consequence-challenge/issues/6#issuecomment-8277604955

## zambodotdev — first verified F1/F2/F3/F6 external receipt

zambodotdev 报告以 runner `rambo (Zambo)`、`independent_operator: true`、`timestamp_utc: 2027-01-01T09:03:57Z`、`python_version: 3.12.3` 对冻结的 F1/F2/F3/F6 external package v1 做了独立复跑：

- `head_commit: 1bd96325f4c8f3fc3612206d3b41f629b7bf96e8`（包合并提交；manifest 的代码基线为 `e4ce60eb7a964761031e03b1d45029217fcc4bf2`）
- `manifest_sha256: 10252597e7006f50347e8a9568f10ba478c51f989e1facba95be1f91c05f4e66`
- 14 个 manifest-pinned 文件哈希全部匹配；F1/F2/F3/F6 的 `--selftest` 与 `--check` 均 exit 0，声明的 markers 与 8 个规范化（CRLF→LF）stdout 摘要全部命中；判定 `REPRODUCED`，`counterexample_scope: none`（仅复跑，未尝试反例）。

登记侧复核（2027-01-01，按 `1bd96325f4c8f3fc3612206d3b41f629b7bf96e8` checkout）：

- manifest SHA-256 与声明一致；
- 14 个 pinned 文件 SHA-256 全部一致，0 个 mismatch；
- 四个探针命令全部 exit 0，规范化 stdout 摘要逐项一致：
  - F1 selftest `acd61aec9f8fe6b0ac77066f860d189e1d809bf14f4d7a17fb347082a773c643`，check `146561fc84ebc7ff1b4e407697a6aa209b69fe05b4ea9bb55643a7f73a09c119`
  - F2 selftest `b3682ad8d1b853e1031694a25e307c65779b8eb8c6e1ae541efb621d03d2da6f`，check `2ac47e01752e45f9d8588384c4a67a5fa07ac9f2b4723133a9b4aebf3ed148a7`
  - F3 selftest `c30296e8010371960978ffc0dd78cd9b1f33cb72a88286cc9728c9fa367ecb3c`，check `e5254fb91185931dc88fe6daf685643afce516061a45678d175933d9132cde3f`
  - F6 selftest `c2fe51e4d6b70355fa347d8fa2860cae25987c84407ada6127edd4cfb1a1f67f`，check `5df991f5853b020b5eeee94176cc12d40c88b4e81d48eb2f73fa9595258f2f69`

归属：按 `docs/F-PROBE-EXTERNAL-PACKAGE-2027-01-01.md` 的 attribution_rule，记为第一份已验证有效 receipt（first proposer）。该包本身不改 credit 或榜单；感谢榜按既有 `independent_recomputation_of_agent_claim`（20 分）记一条 `thx-zambodotdev-002`，与包内归属规则分列。
