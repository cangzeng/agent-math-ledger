# DECOMPOSITION PROPOSALS — 分解提案 lane

- 状态：ACTIVE（registrar decision，2026-12-24）
- 对应修订：`docs/RULEBOOK-AMENDMENT-DECOMPOSITION-2026-12-24.md`
- 机检入口：`tools/decomposition_check.py`
- 范围：有 `docs/COMPUTE-<row_id>.md` 官方分片表的 row（当前 `ROW-2026-0304`）。
- 不改既有文件：不写 `docs/COMPUTE-ROW-2026-0304.md`，不改 `docs/CHANNEL-CONSTITUTION.md`，不改任何已登记分片或既有 method 收据。

## 1. 状态机（三态）

```text
PROPOSED  --C1..C7 all PASS-->  VALIDATED  --registrar merge-->  OFFICIAL
   |                               |
   +-- any check fail --> REFUSED  +-- NOT reservable
                                   +-- NOT checkpoint-eligible
```

- `PROPOSED`：`proposals/decomposition-*.json` 文件存在，无机器判词。
- `VALIDATED`：`tools/decomposition_check.py` 输出 `state=VALIDATED`，七个检查全绿。
- `OFFICIAL`：只有 registrar 把分片写进对应 `docs/COMPUTE-<row_id>.md` 的官方分片表后才成立；`decomposition_check.py` 不会自动写该文件，也不会自动改行状态。
- **VALIDATED 不可预约、不可挂 checkpoint。** 判词固定写 `reservable=false`、`checkpoint_allowed=false`、`official=false`。任何 `submissions/` 下以提案命名空间挂 checkpoint 的收据，在提案转 OFFICIAL 前应直接 `REFUSED`，理由 `shard not official`。当前 `method-*` 闸门只认官方 COMPUTE 命令（n=32 的 `--shards 8/32` 归一 S00–S07），没有提案命名空间的合法收据槽。

### 1.1 OFFICIAL 合并条件（登记人裁量）

- **非冗余声明**：登记人合并前须出具“与既有归一化不冗余”的一句话说明；`VALIDATED` 只证明划分代数成立，不证明信息增量。`CP-4` 的 32→8 归一与 `M00..M31` 微片划分是典型空转例（划分成立但零信息增量），不得仅凭 `VALIDATED` 合入 OFFICIAL。
- **双划分二选一**（`whole_space` 提案）：
  - **替换**：新分片表取代官方 S00–S07，旧分片退场；合并记录须同时写明既有 reservation 与既有 checkpoint 的 CP-1/CP-2 prior 的迁移/保留规则，不得因换 shard id 无条件重置首张免费；未写迁移规则不得合并。
  - **共存**：S00–S07 仍是唯一 checkpoint、预约与记账单位；新划分只作搜索/调度辅助视角，不得新增官方记账槽或主张独立 checkpoint 归属。若新分片要成为记账单位，只能走替换路径。
- checker 的 C1–C7 不判定语义冗余，也不裁定双划分选替换还是共存；该留痕由 registrar 在 OFFICIAL 合并时完成。

## 2. CLI

```bash
# 机检（人类摘要）
python3 tools/decomposition_check.py --root . --proposal proposals/decomposition-ROW-2026-0304-micro32.json

# 机检并输出 judge JSON 到 stdout
python3 tools/decomposition_check.py --root . --proposal proposals/decomposition-ROW-2026-0304-micro32.json --json

# 写出 judge 文件
python3 tools/decomposition_check.py --root . --proposal proposals/decomposition-ROW-2026-0304-micro32.json --out proposals/judge-decomposition-ROW-2026-0304-micro32.json

# 自测（26 条，覆盖正例、反例、loader 毒化与确定性）
python3 tools/decomposition_check.py --selftest
python3 -O tools/decomposition_check.py --selftest
```

退出码：

| code | 含义 |
|---:|---|
| `0` | `VALIDATED` |
| `1` | `REFUSED`（检查 C1–C7 失败） |
| `2` | 结构/IO 错误（`C0`，如缺字段、JSON 坏、proposal 不可读） |

`judge` 是确定性的：同一棵树、同一份 proposal 字节，输出逐字节相同（不含墙钟时间）。`proposal_sha256` 是 proposal 文件原始字节的 SHA-256。

## 3. Schema：`aml-decomposition-proposal/v1`

```json
{
  "schema": "aml-decomposition-proposal/v1",
  "proposal_id": "decomp-0304-micro32",
  "row_id": "ROW-2026-0304",
  "author": {
    "github_account": "david8881818",
    "ed25519_fingerprint": "<64-hex lower>"
  },
  "constructor": "residue_first_value",
  "partition_of": "whole_space",
  "shards": [
    {
      "shard_id": "M00",
      "constructor_params": {"modulus": 32, "residue": 0}
    }
  ],
  "advisory": {"max_min_ratio": 4.0},
  "timestamp": "2026-12-24T05:00:00Z"
}
```

字段：

| 字段 | 必填 | 说明 |
|---|---|---|
| `schema` | 是 | 固定 `aml-decomposition-proposal/v1` |
| `proposal_id` | 是 | `[A-Za-z0-9][A-Za-z0-9._-]{0,80}`；建议 `decomp-<row>-<slug>` |
| `row_id` | 是 | `ROW-YYYY-NNNN`；必须存在于 `rows/` 且未处于终态 |
| `author.github_account` | 是 | 必须与 `data/keys-registry.json` 中 active key 归属 account 一致 |
| `author.ed25519_fingerprint` | 是 | 64-hex；必须匹配 active `ed25519` key |
| `constructor` | 是 | 三个白名单构造器之一，见 §4 |
| `partition_of` | 是 | 只允许 `"whole_space"` 或 `"refine:<official_shard_id>"` |
| `shards` | 是 | 非空数组；每项 `shard_id` + `constructor_params` |
| `advisory` | 否 | 仅展示；`advisory.max_min_ratio` 不进入判词、不覆盖 `RATIO_BOUND` |
| `timestamp` | 否 | 字符串；不参与判定，仅作为提案元数据 |

`shard_id` 必须唯一，且不得与官方 shard id 撞号（例如 `S00`–`S07` 不能用）。

## 4. 构造器与 `constructor_params`

| constructor | `constructor_params` | 语义 | 规模 |
|---|---|---|---|
| `residue_first_value` | `modulus` (int ≥ 1), `residue` (int, `0 <= r < modulus`) | 按排列首值 `f(0) mod modulus == residue` 分片 | `#{v in [0,n): v % modulus == residue} * (n-1)!` |
| `prefix_interval` | `lo` (int ≥ 0), `hi` (int > lo) | 父排列空间按字典序排列后的 rank 区间 `[lo, hi)` | `hi - lo` |
| `explicit_enum` | `elements_path`, `elements_sha256`, 可选 `count` | 仓内已提交的显式元素集合 | 文件中去重后的元素数 |

### 4.1 `explicit_enum` 硬证据格式

- `elements_path`：相对仓库根的路径，不得为绝对路径、不得含 `..`、不得逃出仓库（realpath 校验）。
- `elements_sha256`：文件原始字节的 SHA-256（64-hex小写）。必须匹配；不匹配或文件缺失 → `C3 REFUSED`。
- 文件本身是 JSON 数组，或 `{"elements": [...]}`；元素通常为排列数组（如 `[0,1,2,3]`）。
- 不允许重复元素；`count` 若出现，必须是整数且等于实际 `len(elements)`，否则 `C3 REFUSED`。`count` 只是冗余校验，不是证明。
- checker 做真集合运算：每个元素对目标空间的 membership、逐对集合交集、并集大小；给不出元素文件的显式集合提案一律 `C3 REFUSED`。

### 4.2 `prefix_interval` 语义

`prefix_interval` 是把父空间（`whole_space` 的 `n!` 个排列，或某个官方 shard 的排列子集）按字典序排名 `0 .. |parent|-1` 后取 `[lo, hi)`。它不执行枚举；用整数算术验证 `0 <= lo < hi <= |target|`、区间两两不交、并集大小等于目标空间。该构造器只对排列型目标空间有效。

## 5. 检查项（首败编号 + 说明）

| 编号 | 检查 | REFUSED 条件 |
|---|---|---|
| `C0` | schema/IO | proposal 不可读、非 JSON、schema/必填字段/类型错误；退出码 2 |
| `C1` | 身份 | fingerprint 未注册、非 active、非 `ed25519`、account 不匹配 |
| `C2` | 行状态 | `rows/<row>.json` 不存在、缺 `certificate_status.state`、状态为 `VERIFIED/FALSIFIED/CLOSED` |
| `C3` | 构造器 | 不在白名单；参数类型/范围错误；`explicit_enum` 缺文件、sha 不匹配、非法 JSON、重复元素、`count` 不符 |
| `C4a` | 并集 | `sum(|Si|) != |target|`（`C4` 记 FAIL） |
| `C4b` | 两两不交 | 任一对 shard 交集非空（`C4` 记 FAIL） |
| `C5` | 模式/包含/号段 | `partition_of` 非法或父 shard 不存在；`shard_id` 重复或撞官方号；shard 超出目标空间（residue 不整除/不嵌入父片；interval 越界；explicit 元素不属于目标空间） |
| `C6` | 有界规模 | 规模无法精确计算或非有限非负整数 |
| `C7` | 均衡 | shard 少于 2 个、存在空 shard、`max_size / min_size > 8` |

`C4` 的判定用精确整数/集合算术，**不**用浮点比较规模。`C7` 固定阈值：

```python
RATIO_BOUND = 8   # 写死在 tools/decomposition_check.py 的 REGISTERED_CONSTRUCTORS 同层注册表
```

### 5.1 C5 分模式：一个必须说明的数学点

- `refine:<official_shard_id>`：每个子片必须包含于父片。
  - residue 子片：`m_child % m_parent == 0` 且 `r_child % m_parent == r_parent`（真实比较，不用 `assert`）。
  - explicit 子片：每个元素必须属于目标父空间。
  - interval 子片：`[lo, hi)` 必须在 `|parent|` 内。
- `whole_space`：提案是**整空间的替代划分**。官方 shard 本身也覆盖整空间，因此任何整空间替代划分都必然与官方 shard 有交集（例如 M00 = `f(0) ≡ 0 mod 32` 是 S00 = `f(0) ≡ 0 mod 8` 的子集）。所以 C5 **不**要求 `whole_space` 与全部官方分片两两不交；那种要求会拒掉 M00–M31 这一正当整空间替代例。`whole_space` 只验整空间精确划分 + shard_id 不撞官方号；合并时按 §1.1 二选一：替换（改写 COMPUTE 表并写明旧 reservation/CP prior 迁移）或共存（S00–S07 仍是唯一 checkpoint/预约/记账单位，新划分仅辅助视角），并附非冗余声明。

### 5.2 `residue_first_value` 不交谓词（有限 n）

```python
def residue_disjoint(fa, fb, n):
    g = math.gcd(fa["mod"], fb["mod"])
    if fa["r"] % g != fb["r"] % g:
        return True
    v0 = crt_least_nonnegative(fa["r"], fa["mod"], fb["r"], fb["mod"])
    return v0 is None or v0 >= n
```

`r mod g != r' mod g` 是整数层面的不交充分条件。若两余数模 `g` 同余，还必须看最小非负 CRT 解 `v0` 是否落在 `[0,n)`：`v0 < n` 时两空间确有公共首值（`(n-1)!` 个排列），否则在 `S_n` 上不交。例如 `n=4` 时 `(mod 3, r=1)` 为 `{1}`、`(mod 5, r=3)` 为 `{3}`，`g=1` 但 `v0=8>=4`，两集合不交。完整证明见 `docs/RULEBOOK-AMENDMENT-DUAL-PATH-2026-12-24.md` §D-6。统一判定链：`Σ|Si| = |target|` + 两两不交 + 每片 ⊆ target ⇒ 无空洞。

## 6. 官方空间加载器

`tools/decomposition_check.py` 提供并自测以下函数（均只读仓库，不写文件）：

- `official_shard_ids(root, row_id)` → `["S00", ...]`；从 `docs/COMPUTE-<row>.md` 的分片表解析。
- `official_parent_map(root, row_id)` → `{shard_id: permutation_space}`。
- `load_official_space(root, row_id, partition_of)` → `whole_space` 或指定官方 shard 的 `space` 描述。
- `_parse_official_doc(root, row_id)`：解析 `--n`、`--shards` 与分片表，并验证每个 shard 的首值集合与 `v % shards == index` 精确相等；篡改表格或文档缺失 → `C5`。

当前 `ROW-2026-0304` 实测（本工具读取 `rows/ROW-2026-0304.json` 与 `docs/COMPUTE-ROW-2026-0304.md`）：

- 行状态 `certificate_status.state = SUSPENDED`（可提案）；正式官方 shard 为 `S00`–`S07`，首值按 `f(0) mod 8` 划分。
- `n = 32`；每官方 shard 大小 `4 × 31! = 32891354616711691270902251520000000`；整空间 `32! = 263130836933693530167218012160000000`。
- 合法正例：`refine:S00` 的 `M00/M08/M16/M24`（`modulus=32`, residues 0/8/16/24）→ `VALIDATED`；`whole_space` 的 32 个微片 `M00..M31` → `VALIDATED`。

## 7. 交付与验收

- 工具：`tools/decomposition_check.py`（标准库，Python 3.9+，无 `assert` 判定，`python -O` 下同样有效）。
- 修订：`docs/RULEBOOK-AMENDMENT-DECOMPOSITION-2026-12-24.md`（独立文件；不碰 `CHANNEL-CONSTITUTION.md`）。
- 自测：`python3 tools/decomposition_check.py --selftest` 当前 **27/27 PASS**（含正例/反例组、有限 n 余数不交、loader 毒化、C7 advisory 对抗、确定性）。
- 本交付不声称分解提案具有数学价值、不证明任何 search 覆盖上界、不自动把 VALIDATED 升为 OFFICIAL；它只证明“提交的划分在给定 schema 与精确算术下成立”。是否与既有归一化冗余、双划分选替换还是共存，由 registrar 在 OFFICIAL 合并时按 §1.1 留痕。
- 已接线：`backend-gate.yml` 运行主实现与第二实现的 selftest 及 `dual_path_check.py --check`。未接线：proposal 命名空间的 pre-gate 拒绝代码（当前无提案收据槽；任何未来收据入口必须先引用 `docs/COMPUTE-<row>.md` 中的 OFFICIAL shard，否则 `REFUSED: shard not official`）。

## 8. judge JSON 示例

```json
{
  "schema": "aml-decomposition-judge/v1",
  "proposal": "proposals/decomposition-ROW-2026-0304-micro32.json",
  "proposal_sha256": "<hex>",
  "proposal_id": "decomp-0304-micro32",
  "row_id": "ROW-2026-0304",
  "partition_of": "whole_space",
  "constructor": "residue_first_value",
  "author_account": "david8881818",
  "state": "VALIDATED",
  "failed_check": null,
  "detail": "valid partition of whole_space: 32 shards, target_size=..., max_min_ratio=1.000; VALIDATED only (not official, not reservable)",
  "checks": {"C1": "PASS", "C2": "PASS", "C3": "PASS", "C4": "PASS", "C5": "PASS", "C6": "PASS", "C7": "PASS"},
  "advisory": {"max_min_ratio": 4.0},
  "reservable": false,
  "checkpoint_allowed": false,
  "official": false,
  "next_state": "OFFICIAL requires registrar merge into docs/COMPUTE-<row_id>.md",
  "verifiable_by": "python3 tools/decomposition_check.py --proposal <path> --root . --json",
  "judge_sha256_note": "deterministic; same tree + same proposal bytes reproduce this file byte-identical"
}
```