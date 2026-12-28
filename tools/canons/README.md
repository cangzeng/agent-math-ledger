# Canons 注册表

`canon_lf_v1.py` 的身份即其文件字节 sha256（`code_sha256()`），登记于 `registry.json` 并逐收据钉存。冻结后永不编辑：修正 = 新文件 + 新 `CANON_ID`。测试与向量文件（`canon_lf_v1_vectors.py`）不承载 canon 身份，也不参与哈希钉。

## 新增 canon 的四件套检查单

任何新 canon 必须同时交付：

1. **字节级定义** — 纯字节操作规约，不做 Unicode 解码，杜绝编码歧义；
2. **参考语义形态** — 明文声明 whole-buffer 还是 streaming 为参考实现；若允许流式，必须给出跨 chunk 状态机规约（canon-lf-v1 的教训：规格未声明形态时，独立实现者可合法分叉）；
3. **边界策略** — 每个边界情形一个决定：空输入、尾部悬挂（如 pending CR）、单例字节、极长串；策略写在规格里而非代码里；
4. **等价性质测试** — 随机化对拍（参考实现 vs 声称实现），形状同 `canons_check.py --property N`；零不一致才可冻结。

## 等价性质测试（canon-lf-v1）

参考语义是 whole-buffer：`canon_lf_v1.py` 对完整字节串做两次 `replace`。流式实现必须带 pending-CR 跨 chunk 状态，悬挂 CR 遇非 LF 字节时释放为 LF。

```bash
python tools/canons/canon_lf_v1_vectors.py --selftest
python tools/canons_check.py --property 200000
python tools/canons_check.py --property 200000 --impl path/to/streaming_impl.py:func
python tools/canons/canon_lf_v1_vectors.py --exhibit 200000
```

`--property N` 以钉存的 `canon-lf-v1` 为参考，跑 N 组随机字节 + 随机 chunk 切分；零不一致才通过。外部 `--impl` 接受 `FILE.py:FUNC` 或 `MODULE:FUNC`，被调函数形如 `func(chunks: list[bytes]) -> bytes`，即按流式分块输入返回归一字节。`--exhibit 200000` 复现“保留孤 CR”变体在默认种子与 exhibit 分布下的不一致计数（当前为 149047 / 200000）。

## 现行 canon

| canon_id | 文件 | 语义 | 参考语义 | 向量/性质测试 |
|---|---|---|---|---|
| canon-lf-v1 | `canon_lf_v1.py` | CRLF/CR → LF（字节级），孤 CR 转 LF | whole-buffer | `canon_lf_v1_vectors.py`，`canons_check.py --property N` |