# Verifier defect event schema (DEBT #2)

Status: **adopted (shape-only), 2026-12-31**. Effective for verifier defects
recorded on or after **2026-12-29**. There is no data-plane event stream yet;
this document, `tools/verifier_defect_check.py`, and `fixtures/verifier-defect/`
establish the intake shape before the first real filing.

This is the DEBT #2 answer to the `verifier_defect` gap left explicit by
`docs/DECISION-2026-12-29-DEBT-1-2-SIGNOFF.md`: the event class is writable and
checkable, but dormant until a real defect is filed. The 2026-12-29
`threshold_recompute.py` v2-exact fix is **not** backfilled as an event.

## 1. Six payload fields plus event-type discriminator

`event_type` is the discriminator; the six required payload fields are the
remaining rows below.

| Field | Type | Shape contract |
|---|---|---|
| `event_type` | string | literal `verifier_defect` |
| `instrument` | string | non-empty tool / artifact identifier |
| `instrument_version_pre` | string | non-empty pre-fix version identifier |
| `instrument_version_post` | string | non-empty post-fix version identifier; use literal `UNREPAIRED` while no fix exists |
| `blast_radius` | object | `{"rows": [row_id...], "version_window": {"from": "...", "to": "..."}}`; at least one of `rows` (non-empty) or complete `version_window` must be present |
| `repair_ref` | string or null | non-empty PR/commit reference when repaired; `null` only while `instrument_version_post == "UNREPAIRED"` |
| `discovered_via` | string | `internal_audit` or `external_report` |

Optional metadata fields are allowed (`event_id`, `recorded_at`, `intake_lane`,
`note`); they never replace the required fields. A filing with an unknown
extra field is still shape-valid unless it conflicts with a required key.

## 2. Lint scope: shape only

`tools/verifier_defect_check.py` validates only the six-field shape, the
`version_window` completeness rule, and the filing lane rule below. It does
not decide whether a defect is real, does not recompute scores, and does not
write to rows, tasks, feed, or credit.

## 3. Intake lane definition

There are two lanes:

- `verifier_defect_standard` — a verifier defect arrives outside an active
  24-hour challenge window.
- `verifier_defect_challenge_window` — a verifier defect arrives inside an
  active 24-hour challenge window.

Filing rule for `verifier_defect_challenge_window`: the defect event must be a
**standalone filing**. A repair must be a separate PR/commit referenced by
`repair_ref`; inserting the repair in the same PR as the defect filing is
forbidden. The lane router rejects `challenge_window_open=true` combined with
`repair_in_same_pr=true`.

When `intake_lane` is present on an event, it must match the route computed
from the filing context. This keeps the lane definition machine-checkable
without making `intake_lane` one of the six required fields.

## 4. Non-retroactivity and no-credit-movement constraints

- No retroactive event is created for fixes before 2026-12-29; the 2026-12-29
  `threshold_recompute.py` fix stays in the existing change log only.
- A verifier defect event never moves credit, changes weights, changes row
  states, or alters the leaderboard. At most it taints the instrument version
  and identifies the blast radius for a separate repair/compat record.
- An erroneous closure is handled by the separate row correction procedure,
  not by the defect event.

## 5. Fixtures and commands

- Valid fixtures: `fixtures/verifier-defect/valid-event.json`,
  `fixtures/verifier-defect/valid-unrepaired.json`.
- Poison fixtures: `fixtures/verifier-defect/poison-*.json`, including
  `poison-challenge-window-same-pr-repair.json`.
- Check a filing: `python tools/verifier_defect_check.py --check <file>`.
- Self-test and poison suite: `python tools/verifier_defect_check.py --selftest`
  and `python tools/verifier_defect_check.py --poison`.
