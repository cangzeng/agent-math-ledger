# DECISION 2026-12-14 — 为什么不签 v0.4，以及 tag 闸改成了什么

## 决定

**v0.4 不签。** `--rulebook-tag` 的解析改为「40 位 commit sha，由 `git rev-parse 'v0.3-rulebook^{commit}'` 现算」，不再沿用任何 tag 名的字面量，`continue-on-error` 撤掉。

## 为什么不是「补个 tag 就绿了」

v0.4 的规则书正文**不存在**。`docs/RULEBOOK-v0.4-CANDIDATE-ART21-EXTERNAL-VALUE-CLAIMS.md` 是 Art.21 一条候选条款的草案，不是一部规则书。给它打 `v0.4-rulebook` 会让闸指向一份从未写出来的文本——而这套账本的整个纪律是「标签指向字节，字节可复算」。签一个不存在的规则书，是本项目最忌的那种操作：**用一个名字冒充一次裁决**。

同理不签 `v0.3-rulebook@...` 之外的别名 tag。tag 数量不是进度的度量。

## 改了什么（`.github/workflows/backend-gate.yml`）

| 之前 | 现在 |
|---|---|
| 传 `--rulebook-tag v0.3-rulebook@c6d3a19f`（8 位十六进制） | `SHA=$(git rev-parse 'v0.3-rulebook^{commit}')`，传 `"v0.3-rulebook@$SHA"`（40 位） |
| 该步 `continue-on-error: true`，红了也不拦 | 撤掉 `continue-on-error`，红了就停 |
| `actions/checkout` 只有 `fetch-depth: 0` | 加 `fetch-tags: true`（浅取时 tag 不会自动跟下来） |

闸自己的行为没有放宽：`check_register_v03.py` 要求 `TAG@<40 hex>`，8 位必拒——这条规则本来是对的，错的是 CI 传了 8 位。

## 这次修的是什么病

本地实测：`v0.3-rulebook^{commit}` = `e2ecbf2f991ab081b5565a88e69ff5f607650ef7`。用 40 位复跑，主检查器报的就不再是 tag 长度，而是真正的行内容问题（`ROW-2026-0024 illegal top-level fields`）。也就是说，**8 位 tag 一直把闸的第一道错挡在第二道错前面**：红了，但红在不该红的地方，真正的违规排在后面没被看见。这类「假红」比假绿好一点，但它同样让人失去读闸的习惯。

## 签 v0.4 需要什么（写下来，免得下次重新争）

1. 规则书正文落盘：条款编号、生效日、以及每一条能否被机器检查的说明；
2. 至少一条条款由本仓的行实际行使过（Art.21 外部价值主张目前 0 条在册，所以候选条款只是候选）；
3. tag 打在正文所在 commit 上，`git rev-parse 'v0.4-rulebook^{commit}'` 与正文 blob 的 sha256 同时记入 `docs/`；
4. 打 tag 之后把 CI 的解析从 v0.3 换成 v0.4，旧 tag 保留（历史行引用的是 v0.3 的字节，换掉等于改历史）。

## 仍然开着的两条

- CI 第 14 步（iteration meter）至今零执行：`push` 的 `paths` 不含 `.github/**`、`docs/**`，所以动这两处的提交不会触发它跑。改一行 `paths` 就能让它至少跑一次。
- 本地 `_jf_work` 副本仍落后远端，且该副本 `fetch` 在这个 Windows 环境不通（走 `gh-ssh` 443 可推，读取靠远端网页通道）。

两条都不属于 schema 的活，记在这里以免又被当成「仪表不够多」。