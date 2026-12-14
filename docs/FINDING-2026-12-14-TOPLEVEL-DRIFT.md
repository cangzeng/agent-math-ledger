# FINDING 2026-12-14 — 顶层字段越界：定性、处置与两个连带发现

**状态**：已处置（B 方案，本次两个 commit），可复核。
**复核对象**：`main` 上 200 个 row 文件的顶层键集。
**复核命令**：`python checker/check_register_v03.py --rows rows --rulebook-tag "v0.3-rulebook@$(git rev-parse 'v0.3-rulebook^{commit}')"`

## 1. 事实

v0.3 的顶层白名单是封闭集：

    row_id + 六大件（object_registration / proposition_registration / certificate_status /
    protocol_slots / budget / history） + {replaces, planted_defect}

200 行里有 19 行带了白名单以外的顶层字段：

| 行 | 越界字段 | 形态 |
|---|---|---|
| ROW-2026-0024 | `read` | 一段阅读指南（散文，指向 harness spec、卷号与复算命令） |
| ROW-2026-0196 … ROW-2026-0207（12 行） | `timer_note` | 字符串数组（2 项），内容是该槽尚未转录的常数清单 |
| ROW-2026-0209 / 0211 / 0212 / 0214 / 0215 / 0216（6 行） | `timer_note` | 同上 |

0208、0210、0213 三号不存在，所以区间写法「0196–0216 共 18 行」是对的，但不是连续 21 行。

主检查器遇到第一张就 exit 1，因此它只报出 0024；后 18 张是全库扫描扫出来的，不是它报出来的。
**这就是"第一处失败遮蔽全库"的形态**：修好 0024 之后，闸会立刻暴露下一处（本文件 §4 就是那下一处）。

## 2. 两个选项与裁决

| | A 白名单化 | B 收回容器 |
|---|---|---|
| 动作 | 把 `read`、`timer_note` 加进 TOPLEVEL_EXTRA | `read` → `object_registration.reading_note`；`timer_note` → history 里一条 `migrated` 事件 |
| 历史行 | 一个字不动 | 动 19 行 |
| 代价 | 白名单从宪法降格为例外清单，此后每个新字段都可援引此先例 | 需动历史行；须逐行证明只搬了字段 |

**裁决：B。** 理由不是"历史行可改"，而是白名单的封闭性是这套账本的立身之本：A 一次就把"可扩"写进宪法，
而先例一旦开出，下一处越界就不必再论证。B 的代价可控：19 行全是 `SUSPENDED`、零证书，只搬字段，
每行追加一条 `migrated` 事件留痕，单独 commit 可整块回滚。

## 3. 执行（B）与自证

- 范围：19 行，全部 `SUSPENDED`，`certificates` 全为空。无一行 VERIFIED/FALSIFIED，因此未触碰任何已闭合状态。
- 搬家规则：`read` → `object_registration.reading_note`（原文逐字）；`timer_note` → history 追加
  `{"event":"migrated","moved_from":"timer_note","content":[…原文逐字…]}`。
- 每行同时追加 `migrated` 事件，写明原字段名与去向；`state`、`certificates`、`budget`、既有历史条目均未改。
- 差异规模（`git diff --cached --numstat`）：19 行里 18 行为 `11 4`，0024 为 `11 4`。
  整块 diff 只有字段搬家与新增事件，无格式重排。行的 JSON 缩进（1 或 2）与行尾（LF/CRLF）按各自原 blob 还原，
  因此不产生整文件 reformat。
- 结果：顶层越界行数 **19 → 0**。

## 4. 修好第一处之后露出来的第二处（已一并处置）

19 行清掉后，闸改报 `ROW-2026-0166: history entry lacks ts/event`。全库扫描（collect-all，不 fail-fast）得：
**5 行、27 条历史条目**用了 `at` / `change` 而缺 `timestamp` / `event`：0166(6)、0167(6)、0168(5)、0169(5)、0170(5)。

处置是**加键不改键**：`at "2026-12-10"` → `timestamp "2026-12-10T00:00:00+08:00"` 且带
`timestamp_precision: "date"`、`at_original: "2026-12-10"`；`change` 原文保留，另加 `event: "anchor_relocation"`。
时刻是不知道的，所以写"日精度"而不是编一个时:分。

**没有做的事**：这 27 条里存在整段重复（同一段 anchor 迁移记了 5 到 6 次）。历史只追加，
去重是治理裁决而不是修复，所以重复条目原样留着，作为一条已知债登记在此，不在此次改动里清掉。

## 5. 连带发现：`git status` 在这个工作副本上看不见行尾变化

- 200 行里 112 行的**工作树字节与 blob 字节不同**（工作树 CRLF、blob LF），但 `git status` 与
  `git diff` 都报干净，`git update-index --refresh` 之后也仍报干净。
- 实测一例：`ROW-2026-0016` blob 4,440 B / 0 个 CRLF；工作树 4,524 B / 84 个 CRLF；
  `git hash-object --no-filters` 得 `8c9173e9`，而 index 与 HEAD 都是 `d50339b1`，`git status` 却是空的。
- 成因是索引里记录了工作树的 size/mtime（4,524），git 据此认为"未变"，不再比对内容；
  EOL 层面的差异因此对 `status` 隐形。
- 后果：**任何以 `git status` 为唯一判据的复查，在这台机器上会漏掉整类字节差异**。
  本次全部改用 `git hash-object` 与 `git cat-file blob` 直接比对，并在写回时按各文件自己的 blob EOL 还原，
  避免把 112 行的行尾噪声带进这两个 commit。
- 这条不修（要修就得整树重写行尾，属治理动作），但必须写下来：**绿不等于同字节**。
- 操作层面的推论，两个都要记：其一，在这台机器上用编辑器改任何文本文件，落盘后行尾会变成 CRLF，
  而 blob 是 LF，直接 `git add` 就会把一个只改了三行的文件记成整文件重写；改完先按 blob 行尾归一，
  再 `git add`，再用 `git diff --cached --numstat` 确认行数增量与改动规模相称。
  其二，复查一律用 `git hash-object --no-filters` 对 `git cat-file blob`，不用 `git status`。

## 6. 复核读数（本次改动之后）

    checker/check_register_v03.py --rulebook-tag v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7
      RULEBOOK GATE: PASS frozen_at=v0.3-rulebook@e2ecbf2f local_sha256=7695d0b27e0f
      EXTERNAL DEMAND TOTAL :   4.0  (threshold >=4 at day 90)
      CHECKER v0.3-MERGED DONE.        exit 0

主检查器自本日起第一次 exit 0。这不是"闸变松了"：顶层越界 19→0、历史条目缺键 27→0，闸的判据一个字没改。