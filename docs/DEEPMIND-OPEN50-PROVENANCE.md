# DEEPMIND-50X2-PROVENANCE — 源仓、许可与快照钉死

> 用途：2026-12-21 批（数学 50 行 ROW-2026-0285..0334；物理 50 行 PHY-0077..0126）的第三方库存来源凭证。
> 本文件在行文件之前落链；与 FC-PILOT 的 `FORMAL-CONJECTURES-PROVENANCE.md` 分开保存，不改旧凭证。

## 1. 源仓

| 项 | 值 |
|---|---|
| 仓库 | `google-deepmind/formal-conjectures` |
| 地址 | https://github.com/google-deepmind/formal-conjectures |
| 本批用途 | 只读挂锚并登记字面陈述；不复制源仓进账本，不向源仓提 PR |
| 本批容量 | 数学 50 条（ROW-2026-0285..0334）、物理 50 条（PHY-0077..0126） |

## 2. License

| 项 | 值 |
|---|---|
| 类型 | **Apache License 2.0**；README 另注明部分材料为 CC-BY |
| LICENSE blob sha | `d645695673349e3947e8e5ae42332d0ac3164cd7` |
| LICENSE 字节数 | 11,358 |
| 核实方式 | 本地 pinned clone 读 LICENSE 前 12 行 + `git hash-object LICENSE` + README Licensing 节 |
| 核实日期 | 2026-12-21 |

## 3. 快照钉死

| 项 | 值 |
|---|---|
| 本批快照 commit SHA | `280e5a84ca27025aa43f8cc96d3ff972b7f4a3d6` |
| commit 时间 | 2026-12-20T21:40:30Z |
| 来源 | `git clone --depth 1 https://github.com/google-deepmind/formal-conjectures.git`（浅克隆 HEAD） |
| 最新 release tag（记录用） | `bench-v1-lean4.27.0` → commit `7a41db3d761324599812d6ca6cb6a9f311046dc7`，发布于 2026-05-06T07:42:07Z |
| pin 说明 | 沿用 2026-12-19 DEEPMIND-S2 批先例，以当前 main commit 为冻结快照；同时登记最新 release tag 的 SHA，旧批凭证不改写 |
| 工具链快照 | `leanprover/lean4:v4.34.1`（blob `ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5`）；`lakefile.toml` blob `8cba68e5c6f5cfe4b3fd5486120ff235c41ce33b`；`lake-manifest.json` blob `3ff1943784e5b5d2ba88256e91fbebb4bcb04428` |

## 4. 逐行归因句

```
Problem statements sourced from google-deepmind/formal-conjectures@280e5a84ca27025aa43f8cc96d3ff972b7f4a3d6, Apache-2.0
```

逐行写入 `object_registration.provenance`；不省略 SHA 与 license 名。

## 5. 红线

| 红线 | 本批状态 |
|---|---|
| 不整仓复制进账本 | 遵守：工作克隆仅用于本地抽取，账本只存锚与字面行 |
| 每行带 license 归因 | 遵守：见 §4 |
| 只读源仓 | 遵守：无源仓写操作 |
| 选货标准先于行文件 | 遵守：selection 文件与本凭证先提交，后提交 rows |
