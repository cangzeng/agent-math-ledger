# 判词范围证书：`scope` 字段（2026-12-28）

原则：**判决必须携带范围证书：本判决在何种模型族上可判定；超出范围的声称不属于本判决，再想要就得先扩族再出证。**

这是把“门只对自己证书覆盖的范围负责”的既有实践写成机器可读字段，不新增计分权重，不改变既有行状态、closure 或 credit。

## 1. 字段约定

新产生的机器判词记录携带：

```json
{"scope": "decidable over <model family>; claims contracted to certificate scope"}
```

- 前缀固定用 `decidable over` 指明模型族，尾部固定包含 `claims contracted to certificate scope`。
- `scope` 是本判词自身的效力范围，不是提交人自报的“我做了很多”的广告语，也不是对外部真实世界的一般性保证。
- 存量判词不追改：没有 `scope` 的旧记录继续按原 schema 有效；从 2026-12-28 起新判决起生效。各门的具体旧记录比较逻辑保持兼容，避免把存量 S1-only 判词倒追成失败。

## 2. 各门当前模型族

| 门 | 新判词中的 `scope` | 落点 |
|---|---|---|
| Lean `lean_stage_check.py` | `decidable over the pinned Lean 4/Mathlib statement-and-proof model family (LEAN-CLAIM-KEY v3: Statement.lean + Proof.lean + core-three #print axioms probe); claims contracted to certificate scope` | `judge()` 输出（含 S1/S2/拒收记录） |
| Method `method_gate.py` | `decidable over method-receipt model family (pinned command + pinned environment + stdout hash); claims contracted to certificate scope; declared receipt scope: <METHOD 的 scope>` | 新写入的 `judge.json` |
| Refutation `refutation_check.py --json` | `decidable over refutation-reversal and canary-isolation audit model family (R1-R4 payload, anti-farming, flag travel, canary isolation); claims contracted to certificate scope` | `aml-refutation-check/v1` 结果的 `scope` 字段 |

`method_gate` 的既有 `scope` 本来承载 METHOD 声明的收据范围，并且被 `shard_cap_check.py` 以子串方式读取；因此新判决把模型族前缀放在前面、保留原声明范围在尾部，既给新 `scope` 证书，也不丢旧语义。

## 3. 非目标与边界

- 不追改 `rows/`、`tasks.json`、`feed/`、`data/leaderboard.json`、`data/global-credit-ledger.json`。
- 不改变任何既有判词的通过/拒绝结论；没有新增 `scope` 的旧 judge 不追溯失败。
- 不改写 Lean 的 `KEEP_FIELDS` 比对集：存量 S1-only `judge.json` 仍按原字段比对；`scope` 字段作为新记录的范围证书随 CI judge 输出保存。
- 不把 `scope` 当成证明本身；`scope` 只声明效力边界，证明与拒绝仍由各自门按原规则判定。

## 4. 本地验证

```bash
python3 tools/lean_stage_check.py --self-test
python3 tools/method_gate.py --root . --poison
python3 tools/refutation_check.py --selftest
python3 tools/refutation_check.py --poison
python3 tools/refutation_check.py --root . --rows rows --json
python3 tools/judge_verdict_check.py --selftest
python3 tools/judge_verdict_check.py --root . --check
python3 tools/governance_diff_check.py --root . --base origin/main
```

治理修正案包见 `docs/RULEBOOK-AMENDMENT-JUDGE-SCOPE-2026-12-28.md`。