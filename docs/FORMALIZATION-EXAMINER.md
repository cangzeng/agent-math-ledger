# FORMALIZATION EXAMINER — `review_memo` / `selection_rationale`

- Scope: a human seated in `data/formalization-seats.json` for one `definition-a` / `definition-b` T2 gap.
- Governing decision: `docs/DECISION-2026-12-25-EXAM-SEATS.md`.
- Structural gate for proposals: `tools/formalization_check.py` (`aml-formalization-proposal/v1`, F1–F7).
- Seat gate: `tools/exam_seats_check.py`.

A seat is a named interface over the existing formalization lane. The examiner's written output is a draft-layer **`review_memo`** (or **`selection_rationale`** when choosing among competing candidates). It is not an aml decision, does not change a row, tier, slot status, receipt, or credit, and does not accept a definition. The only accepted formalization artifact remains an `aml-formalization-proposal/v1` proposal under `proposals/`.

## 1. What the examiner writes

Use one of the two names only:

- `review_memo` — a single candidate proposal was reviewed;
- `selection_rationale` — two or more competing candidates were compared and one is recommended to the registrar for a possible pin.

Do not use a judgment-style label as a document name or field name. The machine-readable seat `memo` field contains only the reference tuple, never definition text:

```json
{
  "proposal_id": "form-...",
  "proposal_path": "proposals/formalization-...json",
  "proposal_sha256": "<64 lowercase hex of the raw file bytes>",
  "pr_number": 123,
  "merge_commit": "<commit or null>",
  "at": "2026-12-25T10:00:00+08:00"
}
```

The `review_memo` / `selection_rationale` text itself belongs in the PR description (or the PR's `## review_memo` / `## selection_rationale` section). This mechanism creates no new ledger, no new registry, and no new file family. The seat file only records the reference tuple and the seat status.

## 2. Required three-part structure

Every `review_memo` / `selection_rationale` has exactly these three parts, in this order:

### Part 1 — Selected definition and why

- Name the selected `proposal_id`, `proposal_path`, and raw-byte `proposal_sha256`.
- State the target `card_id` and quote the obligation anchor (`obligation_sha256` must match the row slot).
- Explain why this candidate is suitable: what object it defines, what decision interface it exposes, what existing ambiguity it closes, and why it is a candidate definition rather than a proof of the underlying mathematical claim.
- For a selection among competitors, name all competing proposals and explain the comparison criteria (fit to the obligation, decidability, failure/refutation surface, ambiguity handling).

### Part 2 — Rejected alternatives and reasons

- List every rejected `proposal_id` / `proposal_path` / `proposal_sha256` with a concrete reason for rejection or non-selection.
- Rejection is not deletion: competitive coexistence remains (`competitive_coexistence/v1`); rejected candidates stay available for revision and future proposals.
- If a candidate fails F1–F7, state the failed check and the raw judge detail; do not rewrite its bytes in place.
- If no candidate exists yet, say so explicitly; write a new `aml-formalization-proposal/v1` proposal through the same lane and then file the memo referencing it.

### Part 3 — Boundary of what the definition can adjudicate

- State the decision interface's actual reach: what inputs and conditions it can accept, what it rejects, and what it cannot decide.
- State the out-of-scope mathematical claims explicitly. A candidate definition passing DRAFT_VALID is a structural, candidate-level artifact; it is not a proof of a theorem and not evidence that any row is CLOSED or T1.
- Point at the ambiguity register entries that could change an outcome; identify residual ambiguities and whether they could change an outcome.
- Record the failure/refutation condition: what observation would make this definition wrong or unusable.

### Template

```markdown
## review_memo

- seat_id: `SEAT-...`
- card_id: `ROW-.../...`
- selected: `proposal_id=...`, `proposal_path=...`, `proposal_sha256=...`
- raw judge: `state=DRAFT_VALID`, F1–F7 PASS, F0–F7 output captured in the PR

### 1. Selected definition and why
...

### 2. Rejected alternatives and reasons
...

### 3. Adjudication boundary
...
```

## 3. Ambiguity registration — reuse, do not create a ledger

There is no new ambiguity ledger. Use the existing two channels:

1. **Proposal-embedded `ambiguity_register[]`** (preferred; `FORMALIZATION-PROPOSALS.md` F6 requires a non-empty array of `{ambiguity, handling, could_change_verdict}` objects). `ROW-2026-0209/T1-search` is the precedent: its register entries became claim events `CE-0001`–`CE-0004`.
2. **`data/claim-events.jsonl` with event type `AMBIGUITY_FOUND`** (`schema: aml-claim-event/v1`), validated by `tools/claim_event_check.py`. Use the existing hash chain (`prev_event_sha256`); do not start a second chain or a second file. The `evidence` anchor should point at `proposals/...json#ambiguity_register[i]`, and `evidence_sha256` is the raw proposal file-byte SHA-256.

If an ambiguity is found only after a pin, use the same existing channels. No new ledger may be introduced for the seat or for the examiner.

## 4. Hash discipline

- `proposal_sha256` is always the **raw file-byte SHA-256** of the proposal file. No UTF-8 re-encoding, no newline conversion, no LF normalisation, no JSON re-serialisation. The same raw-byte rule is used by `tools/formalization_check.py` and `tools/exam_seats_check.py`.
- If a CRLF-rendered command output needs its own precedent hash, add a separate field `stdout_sha256` for that output. Never repurpose `proposal_sha256` for a normalised rendering. Existing fields and their semantics remain unchanged.
- The seat memo's `proposal_sha256` must equal the actual raw bytes; a hash computed over a LF-normalised copy is a check failure by design.

## 5. Review and filing flow

1. **Seat**: self-claim (`OPEN -> SEATED`) or accept a named invitation (`OPEN -> INVITED -> SEATED`, claim handle equal to the invited handle). `0209` is `PRE_PINNED` and frozen; do not claim, invite, review, or move it.
2. **Read**: read the row slot, all merged proposals for the card, and the obligation quote/hash. If no proposal exists, produce one under `aml-formalization-proposal/v1`; do not invent a new proposal schema.
3. **Check**: run `python3 tools/formalization_check.py --root . --proposal proposals/<file>.json`; keep the raw judge output in the PR. The proposal must be `DRAFT_VALID` with F1–F7 PASS.
4. **Write**: file `review_memo` or `selection_rationale` in the PR body with the three parts above. Do not give it a judgment-style label; do not claim acceptance, pinning, tier change, or credit.
5. **Seat update**: update `data/formalization-seats.json` with the selected proposal reference and status `MEMO_FILED`. PR/merge facts are recorded as `pr_number` and `merge_commit`; the seat checker reports offline reachability as `VERIFIED_LOCAL` or `UNMEASURED`, never as online PR verification.
6. **Registrar only**: only the registrar may add a row to `data/formalization-pins.json`. After a pin exists, the seat records only `pin_id` and status `PINNED`; it never duplicates `ratified_by` or `ratified_at`. A rejected seat and a pin with the same proposal SHA/path are a double-source conflict and fail the gate.

## 6. Prohibitions checklist

- [ ] No new ledger, registry, schema, or ambiguity file.
- [ ] No edits to `rows/`, `tasks.json`, `feed/`, `data/admissibility-audit.json`, `data/formalization-pins.json`, or `data/leaderboard.json`.
- [ ] No checker, receipt, prose-only answer, tier change, or credit claimed.
- [ ] No definition text in the seat `memo` field; only the reference tuple.
- [ ] No judgment-style document label; use `review_memo` / `selection_rationale`.
- [ ] `proposal_sha256` is the raw file-byte hash; CRLF/stdout uses separate `stdout_sha256`.
- [ ] 0209 remains `PRE_PINNED` and frozen; its pre-mechanism pin is not rewritten or counted as a new memo.
- [ ] Names and seat counts carry zero pay and zero weight; visibility is not leverage.