# 证明相关性分级（Proof Relevance）

状态：文档级纪律，暂不接 CI。来源锚点：A_09 定理/定义（证明相等与 h-层）；A_08 定理 A（三层失效正交性）。

- **proposition（命题级）**：单 checker 的闭合对象按 proof-irrelevant 处理；同一命题重复闭合是幂等事件，不重复计权。
- **set（集合级）**：双 examiner / 多 verdict 对象是两个可不同 verdict 的集合；每次 verdict 分开收据，不得把第一个 examiner 的结论覆盖第二个。
- 行/卡若仍未区分单 checker 与双 examiner，`proof_relevance` 保持 `UNMEASURED`，不得默认写成 `proposition` 计入幂等。
- 适用边界：A_09 的路径层级只作纪律出处，不建类型论工具，也不改现有冻结行结构。