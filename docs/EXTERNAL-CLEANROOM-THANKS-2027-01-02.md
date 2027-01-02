# 外部净室实现与独立验证器：感谢榜依据（2027-01-02）

Status: **ACTIVE, 2027-01-02.**

本文件是 `data/thanks-ledger.json` 两条 2027-01-02 感谢榜条目的证据底稿，不改变任何行状态、工作积分或结算读数。

## David — 外部净室 Go 实现

- 公开仓库：<https://github.com/david8881818/cangzeng-kernel-v0-cleanroom>
- 允许输入仅两份冻结文件（取自 `cangzeng/agent-math-ledger@f2e488a2734bf5cd580d90875160d44af1bf1c24`）：`SPEC.md` sha256 `cc775ef011c2f9450bde10693aa5bee69c8ab31b0b5e10df69751c1125091f7a`；`vectors.json` sha256 `e4629091b483135f6cb2ee28c19c127fde7ef43d3ad3904e70a5a1f9a56c9877`。污染声明与未读取清单见其 `CLEANROOM.md`。
- 冻结 tag：`v0.1.0-cleanroom` = `eb29f54dd1f01e88f3504c0f32bd9a3645049294`；`v0.1.1-cleanroom` = `0b79ca4f69f4e54b1928b02cd0f15240e18e0b53`（仅增加 `--log`/`--summary` CLI 兼容，`internal/kernel/` 未变）。
- 实现与结果：Go 标准库实现（无第三方模块），`reports/conformance.json` 记录公开向量 28/28 通过（6/6 golden 汇总精确、22/22 poison 按声明错误类拒绝），`reports/selftest.txt` 记录 RFC 8032 Ed25519 向量与严格 JSON/规范化自测通过；2027-01-01 验收记录为非作者技术复跑通过。本机未安装 Go 工具链，本次只回读公开仓库与 tag 证据，未在本机复跑 `go test`。
- 感谢榜口径：`first_external_cleanroom_implementation` 150 分，一条 `thx-david8881818-cleanroom-2027-01-02`。这是感谢榜对首个外部净室实现的认可，不另记工作积分，不闭合任何行；其 PR #322 `external_artifact` 4.0 工作积分仍按既有条目单独保留，不在此重复计入。

## Oliver — 外部净室独立语义验证器与第二旧账重放

- 公开仓库：<https://github.com/oliver6661818/cangzeng-kernel-v0-migration-audit>
- O1 独立语义验证器：`semantics/check_cases.py`（blob sha `57d23c9d9ebd3a08d40427aa994a5675f22e158c`，34197 bytes）在净室防火墙下实现 Kernel v0 SPEC 语义。2027-01-02 在禁用 CRLF 转换的 main 克隆上用 Python 3.12.7 + cryptography 50.0.2 本机复跑 `semantics/check_cases.py semantics/expected_cases.json`：32 例（10 accept + 22 reject），`mismatches=0`。无 cryptography 时的内嵌 Ed25519 回退分支存在 tuple 解包缺陷，本次未把它计为可运行路径。
- O3 第二旧账重放：`migration-row-2026-0222/replay_report.json` 记录 source anchor `47649e0cd18c11bf2d870bfc4a99b390f4fb61f7`，`accepted=true`，`validation_errors=[]`，`expected_state_matches` 与 `legacy_semantic_checks` 全 true，`all_checks_pass=true`。
- 公开向量复核边界：按 `inputs/vectors.json`（sha256 `e4629091b483135f6cb2ee28c19c127fde7ef43d3ad3904e70a5a1f9a56c9877`）本机复跑 `semantics/check_vectors.py` 得到 golden 6/6 通过、poison 21/22 被拒绝、18/22 命中声明错误类；`P22-verdict-chain-mismatch` 被错误接受且未报错。仓库内提交的 `semantics/vectors_selfcheck.json` 声称 22/22 被拒绝、19/22 精确命中，本次无法复现，P22 漏放是待修缺陷。故本条不按完整净室一致性实现计分，不记工作积分，也不把 O1 验证器当作已验收的公开向量实现。
- README 自述 O2（对 David 实现的独立审计）尚未开始，故本次不计 O2。
- 感谢榜口径：`external_cleanroom_independent_validator` 50 分，一条 `thx-oliver6661818-cleanroom-2027-01-02`，覆盖首版独立语义验证器与 O3 第二旧账重放；不记工作积分，不闭合任何行。
