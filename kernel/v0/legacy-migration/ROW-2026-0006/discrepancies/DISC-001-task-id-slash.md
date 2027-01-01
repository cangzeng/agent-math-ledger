# DISC-001 — `task_id` slash in work-package wording vs Kernel v0 ID syntax

- **Classification:** specification ambiguity (work-package instruction vs frozen Kernel v0 schema)
- **Affected artifact:** `legacy/ROW-2026-0006/events.jsonl` seq 2 `task_defined.payload.task_id`
- **Date:** 2027-01-01

## Expected / instruction

The work-package C3 table specifies:

```text
task_id = ROW-2026-0006/Sigma-trace
```

## Actual constraint

`kernel/v0/SPEC.md` §4 (shared payload rules) requires IDs to match:

```text
^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$
```

The character `/` is not in that class. The frozen reference verifier
`kernel/v0/verify.py` uses this regex as `OBJ_ID` in `_validate_payload`, and
the clean-room Go implementation enforces the same rule.

## Minimal reproduction

Take the frozen `legacy/ROW-2026-0006/events.jsonl`, change only seq 2
`payload.task_id` to `ROW-2026-0006/Sigma-trace`, and validate.

Reference verifier result:

```json
{"valid": false, "error_code": "E_PAYLOAD", "message": "task_id invalid"}
```

Clean-room Go verifier result:

```json
{
  "valid": false,
  "error_code": "E_PAYLOAD",
  "error_message": "task_id has invalid format"
}
```

## Resolution used by the adapter

The adapter preserves the legacy slot name and semantics, but substitutes the
nearest allowed separator:

```text
task_id = ROW-2026-0006:Sigma-trace
```

The requested literal and the substitution are both recorded in
`legacy/ROW-2026-0006/mapping.json` under `id_mapping`. No event schema,
expected value, or reference implementation was modified. This is a
legacy→v0 migration naming accommodation only; it is not a proposal to edit
Kernel v0 in place.
