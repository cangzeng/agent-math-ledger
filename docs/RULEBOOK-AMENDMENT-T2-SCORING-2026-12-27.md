# RULEBOOK amendment — T2-SCORING-2026-12-27: T2 draft deliverables earn separate draft credit

Status: **live, 2026-12-27.** The leaderboard previously ranked only by `weighted_credit`
(closure credit). HONG and TINIT therefore appeared at 0.0 despite six and seven landed
external T2 deliverables respectively: they had no ROW demand closure, not a custody or
independence penalty. T2 definition and data work is real external work and can be more
compute-heavy than a short closure, so it is now priced in a separate, hash-checked
draft-credit lane.

## What this amendment changes

1. Adds `data/t2-credit-ledger.json` (`schema: aml-t2-credit-ledger/v1`): the
   register-maintained list of landed external T2 deliverables. Each entry names an
   action from `data/t2-actions.json`, the artifact path and sha256, the actor, the active
   ed25519 fingerprint when the artifact carries one, and the frozen lane weight.
2. Adds `tools/t2_credit_check.py`: validates the ledger against keys-registry, the T2
   action list, artifact bytes, author/account binding, active-key fingerprints, and
   one-credit-per-`(actor, action_id)`. Registrar-authored pilots (`cangzeng`) are
   refused. `--selftest` poisons weights, hashes, duplicates, action ids, actor, path,
   and the weight map.
3. Extends `tools/build_leaderboard.py`: `total_score = total_credit + t2_credit_total`.
   `total_credit` remains closure credit (`demand_total_from_checker + 10.0 ×
   ext_fc_s2_closed`) and its sum assertion is unchanged. Rows add `t2_credit`,
   `t2_drafts`, `total_score`; top-level adds `t2_credit_total`, `t2_draft_entries`,
   `t2_credit_weights`, `total_score`; related actors' T2 entries are zeroed under Art.9
   (`t2_credit_zeroed_art9`). Ranking becomes `total_score` desc → `weighted_credit` desc
   → `rows_closed` desc → `actor` asc.
4. Updates the generated homepage: the table exposes `total`, `closure`, and `T2 drafts`;
   the bar chart is a stacked total score bar (closure + T2 draft) and the cumulative
   day chart remains closure-only (T2 drafts have no closure timestamp).
5. Updates T2 surfaces and guidance: `tools/t2_actions.py`, `data/t2-actions.json`,
   `T2-ACTIONS.md`, `docs/BOUNTY-T2-DATA-2026-12-25.md`, `docs/OUTSIDER-GUIDE.md`, and
   `docs/DECISION-2026-12-19-LEADERBOARD.md` now state that landed T2 drafts earn separate
   draft credit through the registrar ledger, never closure credit or a tier change.

## Frozen lane weights

| lane | weight per landed deliverable |
|---|---:|
| `data_artifact` | 2.0 |
| `split_proposal` | 2.0 |
| `formalization_rfp` | 4.0 |
| `formalization_compete` | 6.0 |
| `research_definition` | 6.0 |

Eligibility: artifact on `main`, under `proposals/` or `submissions/t2/`, validator-valid
(`DRAFT_VALID` / `SPLIT_DRAFT_VALID` / `DATA_SUBMISSION_WELL_FORMED`), external author
bound to a registered active ed25519 key, one entry per `(actor, action_id)`, and sha256
matching the ledger. Shape validity is still not acceptance; T2 draft credit never closes
a row, never changes a tier, and never creates a receipt.

## Seed account (2026-12-27)

15 landed external deliverables, `t2_credit_total=68.0`:

| actor | entries | T2 credit | source |
|---|---:|---:|---|
| david8881818 | 1 | 2.0 | `submissions/t2/ROW-2026-0001/O5/manifest.json` (data artifact) |
| hong9great | 6 | 36.0 | six `proposals/formalization-*-hong9great.json` (research definitions) |
| oliver6661818 | 1 | 2.0 | `submissions/t2/ROW-2026-0001/O1/manifest.json` (data artifact) |
| tinitbig | 7 | 28.0 | six formalization drafts (4.0/6.0 lanes) + one split proposal (2.0) |

Board totals: `total_credit=242.0` (unchanged), `t2_credit_total=68.0`,
`total_score=310.0`. Ranked actors: david8881818 236.0, hong9great 36.0, tinitbig 28.0,
oliver6661818 6.0, zambodotdev 4.0, ziqingsuper 0.0.

## D-table — boundaries

| id | boundary of this amendment |
|---|---|
| D1 | `total_credit` remains closure credit; T2 draft credit is separate and never enters the demand account or `ext_fc_s2_credit`. |
| D2 | No top-level row bytes, closure events, certificates, or receipts change; the affected-rows manifest rehashes all 430 rows unchanged. |
| D3 | Only landed external T2 deliverables under `proposals/` or `submissions/t2/` are eligible; open PRs are not eligible; `cangzeng` registrar pilots are refused. |
| D4 | Related actors remain listed but their T2 credit is zeroed under Art.9; `ziqingsuper` stays registrar_custodial and at 0.0. |
| D5 | Historical receipts and prior amendments are not rewritten; this amendment supersedes the "T2 drafts earn no credit" wording in `T2-ACTIONS.md` / bounty text going forward. |
| D6 | Rollback is one inverse patch restoring the pre-amendment leaderboard, T2 surfaces, docs, and adding/removing this amendment's ledger and tool. |

## Enforcement status

- Ledger validator: `python tools/t2_credit_check.py --root .` PASS
  (`entries=15 actors=4 total_credit=68.0`); `--selftest` PASS 7 checks.
- Leaderboard: `python tools/build_leaderboard.py --rulebook-tag
  v0.3-rulebook@e2ecbf2f991ab081b5565a88e69ff5f607650ef7 --check` PASS
  (`total_credit=242.0 t2_credit=68.0 total_score=310.0 actors=6`); `--poison` PASS.
- T2 surfaces: `python tools/t2_actions.py . --selftest` PASS 34 checks.
- Governance gate: `python tools/governance_diff_check.py --root . --base
  cf1f129611184305ba822f9573a00c1df98a58e4` (run after landing commit; receipt below).
- No row bytes change. The affected-rows manifest rehashes all 430 rows.

## Bundle

- **Amendment receipt**: this file.
- **Affected-rows manifest**: `docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-affected-rows.json` (430 rows, no row byte changes).
- **Rollback pointer**: `docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change**: `cf1f129611184305ba822f9573a00c1df98a58e4`.
- **Inverse application**: `git apply -R docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-rollback.patch` (or `git revert` the landing commit, then rerun the bundle gate).
- **Pinned artifacts** (sha256):
  - `data/t2-credit-ledger.json`: `51e80ac847e11f88bbf6cacc4317132cc4cbfe535ba879b5a6f2a8fe2a2e9538`
  - `data/t2-actions.json`: `4d6bcc510ad45e297ce689b0bb49efb9048d933862b501744c0c51f9fb624a9a`
  - `T2-ACTIONS.md`: `eaef5cd0f97725e1b0e4f476c47acca65c1212f642951b410e38da765bc0d1d6`
  - `data/leaderboard.json`: `5b4907bbe18f21f46adf4c5c7b6fa02753d25447e50945a6d8d42108caba01e2`
  - `index.html`: `9046ccb36e746f9fcbdfe0151e64280936985ef1e8eba209d850af872a408711`
  - `tools/build_leaderboard.py`: `68b9455cee2f263b2fa1be036381bc615faad073a51a2c5c63c9a0738833c4c1`
  - `tools/t2_credit_check.py`: `3c1fc199076dfdb06901ab051aa5e0a03d6515506aad228399985cb237cfc1ac`
  - `tools/t2_actions.py`: `c3e7ef33abd4269c47f115c54f9f800c42ade4c4489c12461b2199717dfc874f`
  - `docs/DECISION-2026-12-19-LEADERBOARD.md`: `0c092a08d8bbee74b473a4c2378de24c6550ba78a30ca72be51dc00cb5200fcc`
  - `docs/OUTSIDER-GUIDE.md`: `40917b6d1a62daf7772863ebe3549bf5947d714b06b23d3d109c88c3eec566b6`
  - `docs/BOUNTY-T2-DATA-2026-12-25.md`: `7f045e09e9204916277c7be33c0f47be0ddfe544c153760dfeab953db58de26d`

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "T2-SCORING-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "cf1f129611184305ba822f9573a00c1df98a58e4",
  "changed_governance_paths": [
    "tools/build_leaderboard.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-T2-SCORING-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "data/t2-credit-ledger.json": "51e80ac847e11f88bbf6cacc4317132cc4cbfe535ba879b5a6f2a8fe2a2e9538",
    "data/t2-actions.json": "4d6bcc510ad45e297ce689b0bb49efb9048d933862b501744c0c51f9fb624a9a",
    "T2-ACTIONS.md": "eaef5cd0f97725e1b0e4f476c47acca65c1212f642951b410e38da765bc0d1d6",
    "data/leaderboard.json": "5b4907bbe18f21f46adf4c5c7b6fa02753d25447e50945a6d8d42108caba01e2",
    "index.html": "9046ccb36e746f9fcbdfe0151e64280936985ef1e8eba209d850af872a408711",
    "tools/build_leaderboard.py": "68b9455cee2f263b2fa1be036381bc615faad073a51a2c5c63c9a0738833c4c1",
    "tools/t2_credit_check.py": "3c1fc199076dfdb06901ab051aa5e0a03d6515506aad228399985cb237cfc1ac",
    "tools/t2_actions.py": "c3e7ef33abd4269c47f115c54f9f800c42ade4c4489c12461b2199717dfc874f",
    "docs/DECISION-2026-12-19-LEADERBOARD.md": "0c092a08d8bbee74b473a4c2378de24c6550ba78a30ca72be51dc00cb5200fcc",
    "docs/OUTSIDER-GUIDE.md": "40917b6d1a62daf7772863ebe3549bf5947d714b06b23d3d109c88c3eec566b6",
    "docs/BOUNTY-T2-DATA-2026-12-25.md": "7f045e09e9204916277c7be33c0f47be0ddfe544c153760dfeab953db58de26d"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->