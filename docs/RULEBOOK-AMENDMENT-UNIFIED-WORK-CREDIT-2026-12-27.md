# RULEBOOK AMENDMENT — UNIFIED WORK CREDIT ACROSS THREE LEDGERS (2026-12-27)

**Receipt id:** `UNIFIED-WORK-CREDIT-2026-12-27`
**Supersedes:** the zero-credit boundary in `docs/RULEBOOK-AMENDMENT-T2-SCORING-3X-2026-12-27.md` D2 for receipts,
reproductions and S1-only `ARTIFACT_STATED`, and the matching display-only clauses in
`docs/DECISION-2026-12-19-LEADERBOARD.md` and `docs/OUTSIDER-GUIDE.md`.
**Does not change:** `rows/*.json` bytes, row states, tiers, closure certificates, T2 lane weights,
custody records, or any historical receipt. Math closure credit remains computed by the checker;
historical amendments remain in place.

## 1. Decision

| # | Rule |
|---|---|
| D1 | **One board, three ledgers.** The math leaderboard joins math closure credit (checker Demand + EXT-FC S2), physics/falsification closure rows, T2 draft credit, and the new work-credit ledger. `total_score = total_closure_credit + t2_credit + work_credit`. |
| D2 | **Non-math closure lane.** Physics and falsification closure rows are read from `data/global-credit-ledger.json` (`closure_entries`). Weight is frozen at 4.0 per closed row, matching the physics demand unit; math rows stay in their existing checker. Closure receipts are excluded from the work ledger to avoid double payment. |
| D3 | **Work-credit lanes and frozen weights.** `method_receipt = 4.0`, `reproduction = 4.0`, `s1_artifact = 2.0`, `external_artifact = 4.0`; weights live in `tools/global_credit_check.py`. The seed ledger is `data/global-credit-ledger.json` (`global-credit-ledger/v1`), pinned to the three source commits and per-artifact sha256. |
| D4 | **Scope of the seed.** Method receipts: 41 landed math/falsification receipts (latest `threshold_recompute_receipt` per falsification row; both settlement rehearsals; external audit receipts; math method receipts including checkpoints/method notes). Reproductions: 18 landed external receipts (deduplicated by ledger + artifact path across `external-receipts.json` and physics/falsification docs). S1-only: 3 `ARTIFACT_STATED` cards. Merged external artifacts: 2 merged `weijiewu8` math PRs (#63 Python 3.9 compatibility for the finite census; #64 QGB-02 equality-case proof + finite cross-check) that were in no receipt/T2 lane. `weijiewu8` also holds the physics PHY-0056 reproduction receipt and the falsification FAL-0013 calibration receipt. |
| D5 | **No double payment.** `closure_receipt` pointers stay display-only; a physics doc whose author is the row's `closure_actor` is skipped; the three cross-ledger receipts already listed in math `data/external-receipts.json` are counted once by `(ledger, artifact path)`; repeated threshold refreshes pay only the latest receipt per row. |
| D6 | **Art.9 is unchanged.** A related actor is listed and credited 0 in every lane. `ziqingsuper` has 16.0 work credit (`method_receipt` 8.0 + `reproduction` 8.0) and carries `work_credit_zeroed_art9=16.0`; the board total excludes it. |
| D7 | **Boundary.** Work credit is not closure credit: it never closes a row, changes a tier, authorizes a receipt, or creates a demand claim. New work entries require a merged artifact and registrar registration in `data/global-credit-ledger.json` with the same pinned-commit + sha256 discipline. Existing rejections remain zero-credit records. No attention signal is read. |

## 2. Arithmetic snapshot at seed (2026-12-27)

```
math closure credit   = 242.0  (Demand 202.0 + EXT-FC S2 40.0 = 4 x 10.0)
physics closure credit = 48.0  (12 closed rows x 4.0; all david8881818)
falsification closure  =  0.0  (no verdict row closed at seed)
total_closure_credit  = 290.0  (math 242.0 + physics 48.0)
total_credit          = 242.0  (legacy field preserved = math closure; FAL/ledger_probe reads it)
T2 draft credit       = 204.0  (15 entries, 3x weights unchanged)
work credit (paid)    = 234.0  (64 entries, 250.0 gross; 16.0 Art.9 zeroed)
total_score           = 290.0 + 204.0 + 234.0 = 728.0
```

Per-row fields: `weighted_credit` = math closure (legacy, sums to 242.0), `cross_closure_credit`
= physics/falsification closure (sums to 48.0), `total_closure_credit` = weighted_credit +
cross_closure_credit (sums to 290.0); `total_score = total_closure_credit + t2_credit + work_credit`.

Actor snapshot: david8881818 360.0 (closure 282.0, T2 6.0, work 72.0); hong9great 176.0
(T2 108.0, work 68.0); tinitbig 88.0 (T2 84.0, work 4.0); oliver6661818 84.0 (closure 4.0,
T2 6.0, work 74.0); weijiewu8 16.0 (work 16.0); zambodotdev 4.0 (closure 4.0); ziqingsuper
0.0 listed (work 16.0 zeroed under Art.9). `as_of` remains the latest math demand closure
(`2026-12-23T09:16:52+08:00`).

## 3. Enforcement status

- `tools/global_credit_check.py --root . --selftest` and `--root .` validate schema, frozen
  weights, unique ids, duplicate artifact paths, summary arithmetic and pinned URLs.
- `tools/build_leaderboard.py` imports the checker, joins closures/T2/work, asserts every
  sum identity, and refuses to write on mismatch; `--check` / `--poison` cover rebuild and
  Art.9 zeroing.
- `data/leaderboard.json` and the `LEADERBOARD` block of `index.html` are regenerated from
  the same buckets; the bar chart has three stacked segments (closure, T2, work) and the
  cumulative chart includes physics closure facts.
- `data/published-readings.json` is restamped to the rebuilt leaderboard sha256 and the
  commit carrying the new readings.

## 4. Affected rows

No row bytes change. The affected-rows manifest rehashes all 430 top-level rows:
`docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-affected-rows.json`.

## 5. Bundle

- **Amendment receipt:** this file.
- **Affected-rows manifest:** `docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-affected-rows.json` (430 rows, no row byte changes).
- **Rollback pointer:** `docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-rollback.patch`.
- **Parent tip pinned before this change:** `def09c5a30107cddf617ba3a0244b1a931157d8b`.
- **Inverse application:** `git apply -R docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-rollback.patch` (or `git revert` the landing commit, then rerun the bundle gate).

<!-- GOVERNANCE-RECEIPT-BEGIN -->
```json
{
  "receipt_id": "UNIFIED-WORK-CREDIT-2026-12-27",
  "policy": "docs/GOVERNANCE-DIFF-POLICY.md",
  "parent_commit": "def09c5a30107cddf617ba3a0244b1a931157d8b",
  "changed_governance_paths": [
    "tools/build_leaderboard.py"
  ],
  "affected_rows_manifest": "docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-affected-rows.json",
  "rollback_patch": "docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-rollback.patch",
  "rollback_command": "git apply -R docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27-rollback.patch",
  "pinned_artifacts": {
    "tools/build_leaderboard.py": "5799a6d8ad4a83ad77cb7e60db1f854d24f9b4afffef100b62297e496b085019",
    "tools/global_credit_check.py": "53759509f54ed40ec8e0fc0f3b922d9a62cc37a98d7e07364296f7bae0cabae0",
    "data/global-credit-ledger.json": "ac04c2ed0adcb2f0ff35aac2c823780dff2c983ed48d9ccd798a47547871bea4",
    "data/leaderboard.json": "43e00616d5229443b4ae23cfe35ffa72620782b79a92f57c70f8491522abee94",
    "index.html": "7a047c941cb3fda530a8e50f6ec6444dd1a2dac02dad7e28b695e041d6a2aec1",
    "docs/DECISION-2026-12-19-LEADERBOARD.md": "7f059d389331693745c1ac773fcb64a0e8906a5566c5e1ff0bdac13e99a8e58b",
    "docs/OUTSIDER-GUIDE.md": "dd4c7f4b1fa319d998f67d9496efe54174142e29637f68aeabb52758d7d8fc8b"
  }
}
```
<!-- GOVERNANCE-RECEIPT-END -->