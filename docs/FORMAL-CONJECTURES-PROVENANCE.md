# FORMAL-CONJECTURES-PROVENANCE.md — 源仓与快照钉死

> 用途：FC-PILOT 批（行 0117–0126）的第三方库存来源凭证。任何引用本批行的文书，
> 归因以本文件为准。本文件四要素齐备；缺一项则本批视为未取得合法来源。

---

## 1. 源仓

| 项 | 值 |
|---|---|
| 仓库 | `google-deepmind/formal-conjectures` |
| 地址 | https://github.com/google-deepmind/formal-conjectures |
| 性质 | DeepMind 维护的数学猜想 Lean 4 形式化库存 |
| 本批用途 | 以「主张入户」方式登记 10 行（lane=external），**不复制仓库内容，只挂锚与字面陈述** |

## 2. License

| 项 | 值 |
|---|---|
| 类型 | **Apache License 2.0**（原始 `LICENSE` 文件第 2 行即 "Apache License / Version 2.0, January 2004"） |
| 判定 | 非限制性许可 → 本批**继续**（若为限制性许可，按任务书应立即停批，只锚定不复制） |
| LICENSE blob sha | `d645695673349e3947e8e5ae42332d0ac3164cd7` |
| LICENSE 字节数 | 11,358 |
| 原文链接 | https://github.com/google-deepmind/formal-conjectures/blob/7a41db3d761324599812d6ca6cb6a9f311046dc7/LICENSE |
| 核实方式 | GitHub Contents API 直取 + base64 解码首 12 行阅读（非依赖第三方转述） |
| 核实日期 | 2026-12-05 |

## 3. 快照钉死

| 项 | 值 |
|---|---|
| release tag | `bench-v1-lean4.27.0` |
| tag 发布时间 | 2026-05-06T07:42:07Z |
| tag 指向 commit SHA | `7a41db3d761324599812d6ca6cb6a9f311046dc7` |
| 取法 | `GET /repos/google-deepmind/formal-conjectures/git/refs/tags/bench-v1-lean4.27.0` → `object.sha`（`object.type = commit`） |
| 子集文件 | `FormalConjectures/Subsets/FC100OpenSet1.lean`，blob `9e736feab5902f536d7cf7fc4d9325d9166c9e0d`，10,061 字节，225 行 |
| 子集性质 | 该文件自述：`A random subset of 100 open research problems, drawn uniformly at random from all problems with the 'category research open' tag.` |

**钉死理由**：靶子不随源仓发版漂移。本批所有锚都指向 `7a41db3d…` 这一个 commit，
而非 `main`；源仓后续即便改动这些文件，本批行仍指向已钉死的字节。

## 4. 工具链快照（供证书规格引用，不单独成文上链）

| 项 | 原值 |
|---|---|
| `lean-toolchain` | `leanprover/lean4:v4.27.0`（blob `2bb276aae9b280aaa44fa3c21d2be1d4bc0c9862`，24 字节） |
| `lakefile.toml` | blob `fad7999d3e98d2f768f38d4db991dbdc7516ae96`，1,849 字节 |
| `lake-manifest.json` | blob `13a1771e215c0200be3db3d1d6881017a1f5d179`，3,129 字节（mathlib 钉版以该 manifest 为准） |

## 5. 归因句（每条迁移行均须携带）

```
Problem statements sourced from google-deepmind/formal-conjectures@7a41db3d761324599812d6ca6cb6a9f311046dc7, Apache-2.0
```

本批 10 行的 `object_registration.provenance` 字段逐行写入上述句子，不省略 SHA、不省略 license 名。

## 6. 红线自查

| 红线 | 本批状态 |
|---|---|
| 不整仓复制其仓库 | 遵守：未 clone 进账本、未镜像目录；只逐文件取 10 个 blob 用于提取字面陈述 |
| 每行带 license 归因 | 遵守：见 §5，逐行写入 |
| 本批不得向其提 PR | 遵守：全程只读源仓，无任何写操作 |
| 选货标准先于行文件落链 | 遵守：`docs/FC-PILOT-SELECTION.md` 的 commit 先行（commit 顺序即强制） |

---

*核实日期：2026-12-05*
*迁移日期：2026-12-05*
*复核人：待外部审查*
