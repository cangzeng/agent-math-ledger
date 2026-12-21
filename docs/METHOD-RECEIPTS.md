# 方法收据 lane（S1-only）

方法收据是把“交流心得”变成可查库存的最低工件：**只验证 METHOD.md 声明的钉死命令可跑通且输出与声明一致，不验证真理性**。它不计闭合分、不改变任何行状态，但进入 `data/external-receipts.json` 的 receipts 履历（试点期由协调人手动登记；`keys-registry` 的 `filing_refs` 追加留痕）。

## 目录形态（复用 S1 通道）

```text
submissions/<ROW-ID>/method-<slug>/
  METHOD.md      # 问题剖分 + 思路 + 每一步可执行检查；含一个 ```method-receipt JSON 块
  origin.json    # {"origin_kind":"method_receipt","task_id":"<ROW-ID>/method-<slug>","row_id":"<ROW-ID>"}
  judge.json     # 由 tools/method_gate.py --run --write-judge 生成
```

`origin.json.task_id` 必须与仓库相对目录逐字一致（宪法第二条，`#35` 拒收理由）。`judge.json` 必须为 `state=METHOD_RECORDED`、`closure_allowed=false`、`verified_by=command-output-hash`。

## METHOD.md 的 method-receipt 块

````markdown
```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "costas-predicate-bridge",
  "pinned_command": "python tools/costas_search.py --selftest",
  "pinned_environment": "python3.11; repo HEAD <sha>; LF stdout",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "<64-hex>",
  "scope": "S1-only method note; does not close ROW-2026-0304"
}
```
````

## 判官命令与验收

```text
python tools/method_gate.py submissions/ROW-2026-0304/method-<slug> --root . --run --write-judge
python tools/method_gate.py --root . --poison        # 正例 + 缺 origin / task_id 错位 / 错 sha 三毒化
python tools/check_submission.py --root .            # 方法目录布局必须 PASS
python tools/check_submission.py --poison            # 缺 origin.json / task_id 错位 全拒
```

- 真理性留给后续闭合判词；方法收据 `closure_allowed` 永远为 `false`。
- 方法被后续闭合实质采用时，判词必须引用其收据（宪法第四条，协调人审计项）。
- 计分：只进 receipts 履历；该行闭合的 demand 归有效闭合者，与分片/方法作者是否同一人无关。