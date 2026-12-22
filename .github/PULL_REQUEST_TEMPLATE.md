## Submission

- `Task:` EXT-FC-XXXX / ROW-... / method receipt
- `Lane:` EXT-FC S2 / EXT-FC S1-only / method receipt / other
- `Claim:`
- `Not claimed:`

### Pre-PR checks

- [ ] `python tools/check_submission.py --root .` exits 0 (`well formed`)
- [ ] `python tools/build_external_deepmind.py . --check` passes (after regenerating derived files if `submissions/**` changed)
- [ ] `python tools/lean_stage_check.py <card_id> <submission_dir> --root .` was run locally
- [ ] `judge.json` committed with the same verdict fields as CI: `card_id`, `s1`, `s2`, `state`, `closure_allowed`, `verified_by`, `notes`, `lean_target_sha256`

### EXT-FC lane notes

- **S2**: expected local result is exit 0 and `state=CLOSED`, `verified_by=lean`, `closure_allowed=true`; only this track closes a card and earns 10.0.
- **S1-only**: `lean_stage_check.py` exits 1 **by design** for `ARTIFACT_STATED` (its exit code remains `0 only on CLOSED`). Commit `judge.json` with `state=ARTIFACT_STATED`, `closure_allowed=false`, `verified_by=structure-only`, `s1.pass=true`, `s2.pass=false`. CI accepts this as a zero-credit `ARTIFACT_STATED` overlay (`stage_progress=S1-STATED`) — no closure, no leaderboard credit. `closure_allowed=true` or `verified_by=lean` with `ARTIFACT_STATED` is refused.
- Regenerate and commit derived files touched by a submission (`external-deepmind/cards.json`, `external-deepmind/cards/<card_id>.json`, `external-deepmind/pages/<card_id>.md`, `tasks.json`, `WORK-ORDERS.md` as applicable).