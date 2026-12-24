# DeepMind 50B 数学批次来源与复算说明

- 上游仓库：`https://github.com/google-deepmind/formal-conjectures`
- 钉死快照：`5f2098d5aa4410777edbbc2d49b5b8671eec7835`（2026-12-23T21:23:27Z；本次 fetch main 的 commit）
- 最新 release tag：`bench-v1-lean4.27.0`，tag 指向 commit `7a41db3d761324599812d6ca6cb6a9f311046dc7`；仅作版本参照，靶子锚定在 main commit。
- 许可证：Apache-2.0（代码与 Lean 文件）；显式保留逐行 `license` 与 `provenance`。
- Lean 工具链（快照根 `lean-toolchain`）：`leanprover/lean4:v4.36.0`；`lake-manifest.json` blob `0abd83005cf5132a532f8f8b5b175c9e16d4a01c`。
- 提取方法：读取 `FormalConjectures/**/*.lean`，筛选 `@[category ... research open ...]`，取属性行到声明签名的行范围；`statement_en` 为该范围内声明签名的字面文本（去换行折叠空白）；每行 `source_anchor` 带 `@commit:path#Lstart-Lend`。
- 复算：`python checker/check_register_v03.py --rows rows --rulebook-tag "v0.3-rulebook@<HEAD>"` 本地通过；锚核脚本确认 50 条均含 `@[category` 与 `research open`，声明名逐条出现在锚定行范围内。
- 许可与归属：问题陈述归上游作者；本册仅登记库存与可机检锚，不主张对源声明的著作权。
