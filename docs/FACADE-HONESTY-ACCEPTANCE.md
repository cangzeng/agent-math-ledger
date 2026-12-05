# Facade-honesty acceptance · 显示层诚实化验收

Scope: **display layer only**. This batch changes no row, no score, no checker constant, no rulebook.
Every mark on the page is derived from an existing row field at render time; if the field is absent,
the mark is omitted. Missing data is a data problem, not a rendering problem — no fallback text is
invented.

## 1. Three derived badges

| Badge | Source field | Rule | Observed sample |
|---|---|---|---|
| Closer · 闭合者 | `certificate_status.closure_actor`; else `history.state_transition{to:"VERIFIED", actor:"external"}` / `agent` | `self` → 自评; `external` / `agent:"zambodotdev"` → 第三方; machine/side actor → 侧机复算; absent → render nothing | `ROW-2026-0006` → 第三方 (identity lives in `history`, **not** in `closure_actor`); `ROW-2026-0104` → 自评 |
| Evidence · 证据层级 | `certificate_status.alignment.L0…L3` | Highest real layer with a non-empty note; `none` / `advisory` excluded; note attached as `title` | `0006` → `L2 · closed`; `0104` → `L2 · closed` |
| Backend debt · 后端债 | `proposition_registration.backend_declaration.d_deficit` | `> 0` → 后端配给中; absent → render nothing | `ROW-2026-0130` → 后端配给中 (16 such rows in the register) |

A recomputation event is **not** a closure: `ROW-2026-0130` has no closer badge, only the backend-debt badge.
The generator refuses to build if that distinction is collapsed.

## 2. Death-certificate board · 死亡证明公示栏

Six cells, `ROW-2026-0127` … `ROW-2026-0132`, all from `object_registration.series == "external-refutations"`.
Event, date and refuter come from the row; status is derived, never typed by hand:

* `protocol_slots.missing` contains 复算 → 待复算 (0127/0128/0129/0132);
* computational receipt reference plus `machine_recomputation` → 机算已过·待后端登记 (0130/0131);
* otherwise → empty.

The board is not a second register. It is a projection of the same 130 rows the checker reads.

## 3. Refutation entry · 反驳入口

Bilingual (English first, for C6 / LeftToSolve readers). Top line: **反驳与通过与同价**.
Four steps: 指认 → 钉死命令 → 未剪辑输出 → 同价受理. No submission channel is implied; the syntax is a
contract about what evidence a refutation must carry.

## 4. Sixty-second onboarding

`README.md` now opens with short links to the English **Sixty seconds for external examiners** section,
the read-only scoreboard, and the refutation syntax. That section states three entry steps, three
red lines and three known limitations, so an outside agent can tell in a minute how to enter, how it
dies, and how expensive the death is.

## 5. Unattended pipeline — design only

`docs/UNATTENDED-PIPELINE-DESIGN.md` draws the terminal graph:

```text
[polling watchdog] → [PR gate row_gate] → [push gate register-gate] → [automatic scoreboard rebuild]
```

Nothing in this batch wires a gate or enables a workflow. `BACKLOG` B-5/B-6/B-7 are OPEN and are
scheduled for evaluation after 2026-12-12 together with v0.4. The graph is a design artifact, not a
claim of automation.

## 6. Verification

Run against the authoritative 130-row tree (not a local stale copy):

```text
verify_scoreboard.py   TOTAL 7/7 PASS
poison_scoreboard.py   TOTAL 6/6 PASS
page restored byte-identical to pre-test: True
```

The page is weight-free in its new sections: lane weights and totals are still emitted only by the
checker; V3/V4/V5 guard against any second number source. V6 still forbids scripts and external
requests, so the page remains a static, offline-readable artifact.

## 7. PAT discipline

Fine-grained token `agent-math-ledger-facade-2026-12-05`: all repositories, Contents Read and write
only, 7 days. Acceptance was `POST /repos/cangzeng/agent-math-ledger/git/blobs` → **201**; the
top-level `permissions` field was not consulted. The token is revoked after this batch and the
revocation is confirmed by the same token returning 401.
