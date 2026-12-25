# DECISION 2026-12-25 — named definition-examination seats (v2)

- Status: ACTIVE. Effective date: 2026-12-25 (Asia/Shanghai).
- Machine record: `data/formalization-seats.json` (`aml-formalization-seats/v1`).
- Gate: `tools/exam_seats_check.py`; wired as step 20 of `.github/workflows/backend-gate.yml`.
- SLA snapshot: `data/exam-seat-sla-snapshot.json` (`as_of` is committed; the checker never reads the system clock).
- Source manifest: `data/t2-actions.json` now carries the explicit field `triage_class` in {`definition-a`, `definition-b`, `data-missing`}. Checkers read that field, never Chinese note prefixes.

## Decision

Adopt named definition-examination seats as an interface over the **existing** formalization lane. All 18 `definition-a` / `definition-b` T2 gaps get one seat. Seventeen seats start `OPEN`; `ROW-2026-0209/T1-search` starts `PRE_PINNED` because a registrar pin existed before this seat mechanism, and that seat is frozen.

Measured baseline at this decision:

| item | measured value |
|---|---:|
| T2 definition gaps in manifest | 18 (7 `definition-a`, 11 `definition-b`) |
| seats in `data/formalization-seats.json` | 18 |
| `OPEN` seats | 17 (6 `definition-a`, 11 `definition-b`) |
| `PRE_PINNED` seats | 1 (`ROW-2026-0209/T1-search`) |
| existing `proposals/formalization-*.json` files | 16 files covering 15 unique gaps |
| gaps with no proposal yet | 3 (`ROW-2026-0002/D1`, `ROW-2026-0005/Pi1`, `ROW-2026-0007/Pi-decisive`) |
| gaps with competing proposals | 1 (`ROW-2026-0002/D2`, two files) |
| pins in `data/formalization-pins.json` | 1 (`pin-0209-t1-search-2026-12-25`) |

The 16 proposal files are the measured directory content, not the older triage-summary count.

## The four boundaries

### 1. A seat is a named interface, not a new ledger

`data/formalization-seats.json` indexes which definition gap a person is looking at. It is not a new acceptance ledger, not a parallel decision source, and not a new tier track. A seat:

- does not change `rows/`, a card tier, a slot status, or `data/admissibility-audit.json`;
- does not create T0/T1 work, a receipt, settled credit, or a progress score;
- does not replace `docs/T2-ACTIONS.md` or `data/t2-actions.json` as the action-card manifest.

`triage_class` is now an explicit field on every T2 action. The seat checker requires `definition-a` or `definition-b` for definition-lane actions and `data-missing` for `data_artifact` actions.

### 2. A seat memo is a draft-layer memorandum; the only accepted artifact stays `aml-formalization-proposal/v1`

The seat `memo` field stores only a reference:

`{proposal_id, proposal_path, proposal_sha256, pr_number, merge_commit, at}`

It never stores definition prose. Definition prose lives only in an `aml-formalization-proposal/v1` proposal under `proposals/`. The T2 redline is unchanged: `T2-ACTIONS.md` does not accept a checker, an aml decision, or prose-only answer; the only accepted formalization deliverable is still `aml-formalization-proposal/v1`.

`MEMO_FILED`, `PINNED`, `REJECTED` are seat statuses, not acceptance of a mathematical definition and not a tier change. `review_memo` / `selection_rationale` is the examiner's draft-layer writing (`docs/FORMALIZATION-EXAMINER.md`), never an aml decision.

### 3. The word "pin" stays reserved to `data/formalization-pins.json`

A seat never stores `ratified_by` or `ratified_at`. It stores only `pin_id`; the authoritative pin row, including `proposal_sha256`, `ratified_by`, `ratified_at`, and state, is read from `data/formalization-pins.json`.

`PRE_PINNED` is a frozen status for the pre-mechanism 0209 pin: no invitation, no claim, no memo, no 14-day trigger, and no transition. The existing 0209 pin is not retroactively converted into a seat-derived memo/pin in the progress board.

### 4. Zero pay, zero weight; visibility is not leverage

Seat names, memo counts, and pin counts are visibility only. They carry zero payment, zero weight, zero settled credit, and no exchangeability. `data/leaderboard.json` is not read, written, or changed by the seat mechanism. The progress board shows `memos_filed` and `pins_ratified` as separate visibility columns and never folds them into the non-exchangeable progress score.

## State machine

| from | to | condition |
|---|---|---|
| `OPEN` | `SEATED` | self-claim (no invitation required); claim records handle, key fingerprint, tooling disclosure, timestamp |
| `OPEN` | `INVITED` | named invitation with handle, timestamp, and issue-comment id |
| `INVITED` | `SEATED` | claim handle equals the invited handle (case-insensitive) |
| `INVITED` | `DECLINED` | invitee declines; no claim |
| `INVITED` | `EXPIRED` | 14 days with no response; may be re-invited, one active invitation at a time |
| `SEATED` | `MEMO_FILED` | draft-layer `review_memo` / `selection_rationale` filed; memo references proposal, not definition text |
| `MEMO_FILED` | `PINNED` | registrar pin exists in `data/formalization-pins.json`; seat stores only `pin_id` |
| `MEMO_FILED` | `REJECTED` | rejection with non-empty `reject_reason`; a simultaneous pin with the same proposal SHA is a double-source conflict |
| `PRE_PINNED` | — | frozen; 0209 only |

`OPEN` and `INVITED` are the only non-terminal states eligible for the 14-day trigger. The checker uses `age = as_of - created_at`; `as_of` comes from `--as-of` or the committed `data/exam-seat-sla-snapshot.json`, never from the system clock. If `age > sla_days` (14), an `OPEN`/`INVITED` seat needs an invitation record or an allowed exemption (`SUSPENDED`, `superseded`, `PRE_PINNED`).

## Initial invitation targets

The first invitations are limited to four seats:

1. `SEAT-ROW-2026-0002-D1` (no proposal yet, `definition-a`);
2. `SEAT-ROW-2026-0005-Pi1` (no proposal yet, `definition-a`);
3. `SEAT-ROW-2026-0007-Pi-decisive` (no proposal yet, `definition-a`);
4. `SEAT-ROW-2026-0002-D2` (two competing proposals, `definition-a`).

The named invitations were issued on 2026-12-25 in issue #120, one comment per seat:

| seat | card | invited handle | issue comment id | invited at (UTC) |
|---|---|---|---|---|
| `SEAT-ROW-2026-0002-D1` | `ROW-2026-0002/D1` | `streampresence` | 8063465222 | `2026-12-25T10:26:17Z` |
| `SEAT-ROW-2026-0005-Pi1` | `ROW-2026-0005/Pi1` | `andrewkrijdjd-max` | 8063470079 | `2026-12-25T10:26:31Z` |
| `SEAT-ROW-2026-0007-Pi-decisive` | `ROW-2026-0007/Pi-decisive` | `hdxdfff` | 8063467517 | `2026-12-25T10:26:24Z` |
| `SEAT-ROW-2026-0002-D2` | `ROW-2026-0002/D2` | `zambodotdev` | 8063462190 | `2026-12-25T10:26:08Z` |

Each `invited` record in `data/formalization-seats.json` stores the handle, the platform comment timestamp, and `via_issue_comment_id`. A real issue-comment id is required before any `invited` record is written; no invitation record is fabricated. A seat that receives no response within 14 days moves to `EXPIRED` and is not re-invited automatically. The other 14 seats stay cold for now; the 14-day trigger will force subsequent invitations. One exception is unchanged: 30 days with zero claim triggers a background reminder, not an extra invitation; a semantic-escape event can trigger two-examiner review.

## Machine check (`tools/exam_seats_check.py`)

`python3 tools/exam_seats_check.py --root .` verifies, with `--selftest` covering positive and poison cases and `-O` safe (no `assert` dependency):

1. seat ↔ manifest: `card_id` exists, `triage_class` matches the explicit manifest field, `row_id` and `seat_id` agree, and exactly the 18 definition cards are covered;
2. at most one non-terminal seat per `card_id`;
3. legal state shapes and paths, including self-claim and invited paths, `EXPIRED`/`DECLINED` only from `INVITED`, `INVITED -> SEATED` handle equality, and frozen `PRE_PINNED` for 0209;
4. `MEMO_FILED`: `proposal_path` exists, `proposal_sha256` equals the raw file-byte SHA-256 (never LF-normalised), the proposal passes F1-F7, and its target matches the seat;
5. `PINNED`: `pin_id` exists in `data/formalization-pins.json` with matching `proposal_sha256`; `REJECTED` plus a pin with the same SHA/path is a hard violation;
6. 14-day trigger with `--as-of` or committed SLA snapshot only;
7. PR authenticity: offline only checks whether `merge_commit` is an ancestor of `HEAD` (`VERIFIED_LOCAL`); otherwise reports `UNMEASURED`. It never claims online verification of a PR number;
8. sha discipline and poison cases are in `--selftest` (18 checks).

## What this does not change

- `data/leaderboard.json` remains the only settled view and is untouched.
- T2 redline remains: no checker, aml decision, prose-only answer, tier change, or receipt is accepted by a T2 action.
- `formalization_check.py` remains the only structural gate for proposals; no new proposal schema is created.
- `0209` stays pre-pinned and frozen; its existing pin is grandfathered, not reissued or counted as a new seat memo.