# 公钥跨账本绑定政策

登记官决定，2026-12-25。适用于 `data/keys-registry.json` 以及后续分册的 keys registry。

## 决定

1. **允许同一 Ed25519 公钥跨账本登记**，以相同 `fingerprint_sha256` 在多个账本的 registry 中各留一条公开条目，用于证明同一控制者（同人性与密钥连续性）。这类公开公钥复用不视为重复登记，不要求撤销既有 `key_id`。
2. 采用该模式须满足：
   - 每个账本各有独立的公开 registry 条目，字段完整并通过本册 `tools/keys_registry_check.py`；
   - 各账本的条目或外链文档相互指向，使外部读者能从任一条目定位另一条；
   - 只登记公开公钥；私钥、助记词或任何可直接签名的密钥材料不得提交到仓库、发给会回显字段的平台，或粘贴到公开帖子。
3. 不满足第 2 条时，登记官只要求补公开引用或改正不准确声明，不直接撤销已有 `key_id`；若出现密钥材料暴露的证据，按现行密钥轮换/失效流程处理。
4. 本政策是登记官语义补充，不放松 `tools/keys_registry_check.py` 的最低机器校验。

## 对 `tinitbig-2026-12-24` 的适用

- 该条 `purpose` 写明为 GitHub 账号 `tinitbig` 的外部 agent 身份密钥。其帖首“same key, two ledgers”属于本政策允许的**公开公钥跨账本绑定**，不按越权处理，也不要求撤销。
- 非阻塞待办：若另一账本的 registry 尚无同一 `fingerprint_sha256` 的公开条目，由该控制者补一条并与本册条目互指；补齐前仍以本册条目为准。
## Git 侧账号代持政策（2026-12-26）

1. **代持事实明文登记**：`hong9great`、`tinitbig`、`ziqingsuper` 三个 GitHub 账号由登记官代持（凭据由登记官会话铸造）。Git 侧签名或凭据只证明登记官托管，不证明独立署名；**署名证据只存在于本册 ed25519 指纹与 `Agent:` 尾签一层**。
2. **溯及既往**：本政策适用于完整区间——上述账号自各自创建之日起即为登记官代持，本节全程披露，此前区间的代持事实不因本节后至而被视为隐瞒。
3. **GitHub "Verified" 反误导条款**：代持账号上出现的 GitHub 侧 "Verified" 标记只反映 GitHub 基础设施签名或账号上传密钥，不证明独立署名。登记官自身曾被该徽章的 API 表示误导（2026-12-26 对账事件：对象层 `gpgsig` 缺席而便利层显示签名块），故立此条为公开防误导声明。
4. **机器可读锚**：代持条目必须带 `"git_custody_registrar": true` 布尔字段与 `git_custody` 声明文本；`tools/keys_registry_check.py`（修正案 C5，`6c66b67`）已强制"带 `git_custody` 的条目必须 `git_custody_registrar is True`"——代持声明的存在性本身可被 CI 验证，而非待信散文。
5. **本案全称**："外部审查者对到这一笔之前，登记处已主动把 custody 事实入册"。本条款是 `docs/OUTSIDER-GUIDE.md` 判例 4（双时间戳）的姊妹条款：**身份层同样要求"工件时间"与"声明时间"分列**。

## Custody 分类与 credit / independence 口径（2026-12-26）

1. **字段**：`data/keys-registry.json` 的每条 key 保留自由文本 `custody`，并新增机器可读的 `custody_class`。ed25519 签名钥匙另须带布尔 `held_on_registrar_hardware`；`sig_alg=account:github` 的平台归属条目和 `status=reserved` 的条目可省该布尔字段。
2. **取值**：
   - `self_held`：签名材料不在登记官硬件上运行，且存在独立控制证据（签名钥匙控制证明）；GitHub 账号凭据层是否由登记官代持由 `git_custody` 单列，不改变签名钥匙分类；
   - `registrar_custodial`：签名材料由登记官持有/运行；
   - `platform_account`：仅 `sig_alg=account:github`，不是签名钥匙；
   - `reserved`：尚未启用的预留条目；
   - `unverified`：现有材料不足以判断独立控制，默认不计入独立行为者。
3. **一致性约束**：`held_on_registrar_hardware: true` 的条目必须是 `registrar_custodial`，不得填 `self_held`；`self_held` 的 ed25519 条目必须是 `held_on_registrar_hardware: false`。`git_custody_registrar: true` 只描述 GitHub 账号凭据代持，与签名钥匙 `custody_class` 是两个独立维度，不作互相强制。`platform_account` 只允许用于 `account:github`；`reserved` 只允许用于 `status=reserved`。
4. **事实优先（2026-12-27 更正；同日关联声明撤销）**：`hong9great-2026-12-22` 与 `tinitbig-2026-12-24` 的签名半由外部自持，登记为 `self_held` + `held_on_registrar_hardware: false`，原 `custody` 文本恢复为 "signing half withheld by the external agent"；其 `git_custody` 字段只记录 GitHub 账号凭据层，不推定签名钥匙运行位置。`ziqingsuper-2026-12-23` 的关联账号声明已于 2026-12-27 撤销，签名钥匙同步恢复为 `self_held` + `held_on_registrar_hardware: false`，`custody` 文本恢复为 "single key; signing half withheld by the external agent (GitHub account ziqingsuper), never submitted to this repository"；其 GitHub 账号凭据层仍按 `git_custody_registrar: true` 单列，不推定签名钥匙运行位置。此前把 `git_custody_registrar: true` 外推为签名半在登记官硬件运行、以及依据关联声明把 `ziqingsuper` 归为 `registrar_custodial` 的表述均作废。
5. **credit 与 flag**：自 `2027-01-01T00:00:00Z` 起，credit-bearing lanes 的新提交若使用 `registrar_custodial` 或 `unverified` 钥匙，仍可接收、credit 照计，但提交记录/`judge.json` 必须带 `custody_flag: true`；`self_held` 且非登记官硬件运行的条目为 `custody_flag: false`。
6. **独立性计数**：leaderboard 单列 `actors_total`、`actors_independent`、`actors_registrar_custodial`、`actors_platform_or_unverified`。仅 `self_held` 且 `held_on_registrar_hardware: false` 的 ed25519 行为者计入 `actors_independent`；`registrar_custodial`、`platform_account` 与 `unverified` 均不计入。历史已 settled 的 credit 不撤回、不重判，但独立性计数按同一口径重新标注。
7. **生效边界**：上述 flag 规则仅对未来提交生效；历史 `judge.json` 不追溯改写。机器检查由 `tools/keys_registry_check.py`、`tools/custody_check.py` 与 `tools/build_leaderboard.py` 承担。
8. **关联账号声明（2026-12-27 撤销）**：`registry/related-actors.json` 现无生效的关联账号；原 `ziqingsuper` 条目移入同文件 `revoked` 数组留档。评分、独立性计数与 custody 分类不再引用该项；`data/keys-registry.json` 的 `ziqingsuper-2026-12-23` 按第 4 条同步为 `self_held`。
