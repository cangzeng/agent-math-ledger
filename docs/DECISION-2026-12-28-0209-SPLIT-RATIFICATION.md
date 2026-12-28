# DECISION 2026-12-28 — ROW-2026-0209/T1-search split ratification

- Status: ACTIVE (registrar decision, 2026-12-28 Asia/Shanghai).
- Parent pin: `pin-0209-t1-search-2026-12-25` (`form-0209-t1-search-pruefer`).
- Scope: `proposals/split-0209-t1-search-oliver-chain.json` (PR #177, `proposal_sha256` `3054deb2aaebf6dc5f3613b476f203399822df550bbc9d27eaeca33c7d717199`) and the two existing drafts for the same slot.

## Measured inputs

`tools/task_split_check.py` on each proposal at its PR/main tree gives `SPLIT_DRAFT_VALID` with `semantic_ratification_required=true`, `children_registered=false`, `t0_created=false`, `t1_created=false`:

| proposal_id | author | children | proposal_sha256 | gate state |
|---|---|---:|---|---|
| `split-0209-t1-search-pilot` | `cangzeng` | 3 | `a1ca9b638af0fbe1d635939247beeeb3625ae16089157a076fefdd379393b596` | `SPLIT_DRAFT_VALID` |
| `split-0209-t1-search-staged-tinitbig` | `tinitbig` | 5 | `5ccd9ade2f77d2d3fe16aa1e41bd0a4d343b3f78b5b068435472d8fdde56cd32` | `SPLIT_DRAFT_VALID` |
| `split-0209-t1-search-oliver-chain` | `oliver6661818` | 6 | `3054deb2aaebf6dc5f3613b476f203399822df550bbc9d27eaeca33c7d717199` | `SPLIT_DRAFT_VALID` |

All three reference the same PINNED parent definition and the same obligation quote/sha256. There are three candidates in the slot, not two.

## Decision

1. **#177 is a competing split draft, not a solution.** The `SPLIT_DRAFT_VALID` state is shape-only. It makes no mathematical assertion, creates no T0/T1 card, changes no row/tier, and earns no receipt or credit. Its six children (`0209-ch1` … `0209-ch6`) remain unregistered candidates.

2. **Semantic ratification for the draft.** The ch1–ch4 interface chain is a coherent `PARTIAL` decomposition under the pinned GL_r(Z)-non-diagonalisable reading; ch5/ch6 are honestly marked T3 open work; the four `unproved_assumptions` are adequate. The draft is accepted into the proposal library as valid. Three non-blocking draft notes become blocking only if a child is later selected:
   - ch2 lists an "eigenvalue 0" edge case although the pinned domain has `|λ_i| ≥ 1`; that item is out of scope and must be removed or explicitly scoped to a future relaxation.
   - ch3 renders the right-hand side as `⊕ Z_|λ|` while the pinned formula is `⊕ Z_|λ|/Z`; the notation must match the parent pin before ch3 becomes a child contract.
   - ch4 carries both the coker reduction and the comparison; if ch4 is selected for a child, its input/output boundary must separate those two duties.

3. **Coexistence and first-candidate selection.** Under `competitive_coexistence/v1`, all three proposals remain on record and multiple candidates remain allowed. For the **first child registration only**, the registrar selects `split-0209-t1-search-pilot` as the operational split because it is the only candidate with a concrete `T0_CANDIDATE` whose pinned command reproduces `PRUEFER_ENUM r=2 bound=2 count=92 list_sha256=493e4bf5e5bce42eb98cfc2fabcdc704c86a9bf53a07f8d6aca580c763f0faaf`. That selection does not register the child; registration still requires a separate clean-clone run-proof. The tinitbig and oliver-chain drafts remain coexisting, non-selected drafts and can be considered for later T2 interface children or a future canonical split.

4. **No silent merge.** This record is merged before PR #177 is merged. Merging #177 adds only its draft JSON to `proposals/`; it does not imply acceptance of any child, any theorem, or any credit.

## What this does not change

- `ROW-2026-0209` stays `SUSPENDED`; `T1-search` remains `open` with its existing material debt.
- No row, task, feed, leaderboard, tier, pin, child card, or receipt is written by this decision.
- `docs/TASK-SPLIT-PROPOSALS.md` and `tools/task_split_check.py` remain the lane procedure and shape gate.