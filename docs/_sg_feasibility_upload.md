# semantic-grounding 祖籍归位批 — 可行性核对

## 现状

- corpus：28 文件（12 PDF＋12 文本轨＋README/ANCHORING/MANIFEST/.gitattributes），不是近空。
- MANIFEST：12/12 PDF sha256 与本地一致；文本轨 12/12 在链。
- 三仓当前：math 131、physics 44、FAL 8；任务书里的 0133/150 是旧口径。

## 六个初判方向的实际判定

| 方向 | 实际状态 | 是否新增行 |
|---|---|---|
| ATT-07 零点枚举证书＋机检账本 | 有限枚举定理已证；账本是任务，不是开放问题 | 否 |
| ATT-11 RH 库理解债务上界 | 开放上界读数；测量/登记对象，不是定理 | 否（notes） |
| ATT-12 预注册 falsification 条件 | 对齐定理的 partial-recursive / 弱对齐扩展是开放问题 | 是（math） |
| ATT-05 格点 QCD 质量缺口 / Hodge | 论文自标 [measurement] 分类，不是开放定理 | 否 |
| ATT-09 规则书最小模型 | §7 载体映射是已给构造，不是开放问题 | 否 |
| ATT-04 BQP/NP 桥接 | BQP vs NP 是经典开放问题；不是本系列新增 | 否 |

## 实际新增

- math：2 条（SG-01 ATT-08 ζ 桥接；SG-02 ATT-12 partial-recursive 对齐）。
- physics：0。
- FAL：0。

## 查重

- SG-01 与既有 0001（RH）、0019（ζ 免责声明）、0038（鬼边界）是 cousin，不是同题；行内需 S0 谱系注。
- SG-02 未在 131 行中找到同题；与 0015（ATT-06 编码刚性）是 cousin，不是同题。
- ATT-11 与 0015 是 cousin；它是 measurement note，不占行。

## 结论

不把六个方向硬灌成六行。实际 2 行 math；physics/FAL 0，不硬塞。若后续要把 ATT-11 作为测量行，需另立 measurement schema，不混入定理行。
