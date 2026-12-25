# DECISION 2026-12-25 — ROW-2026-0304 shard cap (≤2/8)

## Decision

For `ROW-2026-0304` (32-order Costas array), one verified identity may control at most **2 of the 8 official shards** (`S00`–`S07`) on the same row. This is a per-row, per-verified-identity cap; it is not a global cap across rows.

Effective: `2026-12-25T05:35:00Z`.

## Measured baseline before this decision

The shard table in `docs/COMPUTE-ROW-2026-0304.md` was frozen at its 2026-12-21 opening snapshot and still showed all eight shards as open. The merged receipts on `main` at decision time showed:

| identity | shards with merged checkpoint receipts | count |
|---|---|---:|
| `hong9great` | `S00`, `S02`, `S03`, `S04`, `S06` | 5/8 |
| `david8881818` | `S01`, `S05` | 2/8 |
| `ziqingsuper` | `S07` | 1/8 |

The concentration is **5/8**, not 3/8. The baseline and the corrected status table are recorded in `docs/COMPUTE-ROW-2026-0304.md` and `data/shard-cap-policy.json`.

## Transition

1. **Existing receipts are grandfathered.** No merged `METHOD.md`, stdout hash, checkpoint pricing record, or credit is erased, rewritten, or repriced. This decision changes future shard control, not past receipts.
2. **Over-cap holders release down to the cap.** Retained shards follow the earliest-reservation order, which is `S02` and `S03` for `hong9great`. `hong9great` retains `S02`, `S03` and releases `S00`, `S04`, `S06`, effective immediately. `david8881818` retains `S01`, `S05`; `ziqingsuper` retains `S07`.
3. **Released shards are open to successors.** A different identity's first checkpoint on a released shard is accepted as a successor checkpoint, not as a cross-agent `failed-duplicate`. The released shard's original receipts remain valid historical records; they do not give the releasing identity a veto over successor work. No credit transfers from the releasing identity.
4. **Idle reclaim still applies.** The existing 48-hour no-checkpoint reclaim rule applies to a released shard after a new reservation. If a released shard has no successor reservation or receipt after 7 calendar days, the registrar may reopen it to any identity still within the per-row cap.
5. **Successor assignments are recorded.** A successor checkpoint on a released shard must be entered in `successors[]` of `data/shard-cap-policy.json` by the registrar before merge. `tools/shard_cap_check.py` fails closed on an unrecorded successor.
6. **Deputy registrar stays out.** A deputy registrar may not review, approve, or merge a PR touching a shard they control, a shard they released under this decision, or their own work. This is an application of the existing `self_approval` prohibition.

## What this does not change

- `ROW-2026-0304` remains `SUSPENDED`; no shard checkpoint closes the row or creates closure credit.
- `CP-1`–`CP-5` in `docs/RULEBOOK-AMENDMENT-COMPUTE-PRICING-2026-12-24.md` remain in force for receipts submitted by the same identity on a shard they still control.
- The shard IDs, `--n 32 --shards 8` partition, harness hash, and checkpoint v2 format are unchanged.

## Machine check

`data/shard-cap-policy.json` (`aml-shard-cap/v1`) is the machine-readable record. `tools/shard_cap_check.py . --check` verifies:

- scope is `ROW-2026-0304`, cap is `2`, and official shards are exactly `S00`–`S07`;
- each holder's retained/released sets partition its measured pre-existing shards; retained count is at most 2;
- all 8 shards are accounted for exactly once, and all merged checkpoint receipts on the row map to a recorded holder;
- the corrected shard table in `docs/COMPUTE-ROW-2026-0304.md` names retained holders and released shards instead of the stale all-open snapshot.