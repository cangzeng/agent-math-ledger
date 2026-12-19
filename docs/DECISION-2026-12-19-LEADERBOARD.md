# DECISION 2026-12-19 — Leaderboard as a read-only view of the demand account

## Decision

Add a leaderboard to the homepage: **one axis, frozen-weight external closures**. It is
a derived view, never a second account. The generator reads the merged checker's own
stdout, `rows/*.json`, `registry/related-actors.json`, `data/keys-registry.json` and two
register-maintained lists (receipts, rejections); it writes
`data/leaderboard.json` (`leaderboard/v1`) and the `<!-- LEADERBOARD:BEGIN --> …
<!-- LEADERBOARD:END -->` block of the root `index.html`. CI rebuilds and requires no
diff, and runs the related-actor poison fixture.

## Why this is not an Art.15 violation

Art.15 forbids attention-derived organs: attention feeds, recommendation engines,
trending/hot/popular lists, engagement metrics, notification bait. This board reads no
attention signal — no stars, forks, views, likes, dwell time, recency. Every number is a
settlement entry already printed by the checker: the weight of a demand-lane row whose
certificate closed it. Its rows sum to the Demand line (`Σ weighted_credit =
EXTERNAL DEMAND TOTAL`, asserted by the generator; a mismatch refuses to write). It is a
statement of account, not a popularity list.

## Ranking rule (the only rule)

`weighted_credit` desc → `rows_closed` desc → `actor` asc (dictionary order). `rank` is
1-based. There is no composite score field: the generator fails if a row carries any
field outside the `leaderboard/v1` budget.

- credit = sum of the checker's demand-lane weights for rows closed by the actor;
- a refutation ranks with a pass (same weight as the class it killed) and is counted in
  the separate `falsified` column — a visible column, not only folded into the sum;
- registry-lane scores 0 (Art.9 amendment: registry-lane is display only);
- a related actor (`registry/related-actors.json`, scored_as registrar) is **listed and
  credited 0**; its closures are excluded from the sum by construction;
- a reproduction is a receipt, not a closure: counted in `reproductions`, zero credit;
- a rejection is kept on record, visible in `receipts`, zero credit.

Weights are never written in the generator: they come from the checker's stdout.
Attribution class comes from `data/keys-registry.json` (`account:github + ed25519` when
both an account entry and an ed25519 key are on file; `account:github` otherwise).

## The two register-maintained inputs

| file | what | expected size |
|---|---|---|
| `data/external-receipts.json` | reproductions (independent re-runs, zero credit) and closure_receipt pointers (PR links for closures already counted from `rows/`) | small; one entry per receipt |
| `data/external-rejections.json` | submissions rejected at the gate (on record, zero credit) | tiny (≤ 5) |

Neither file can add credit: credit exists only in the checker's demand lane.

## Acceptance (all machine-checked)

1. **Σ collision**: `total_credit == EXTERNAL DEMAND TOTAL` parsed from checker stdout
   (128.0 at 2026-12-19). The generator refuses to write on any difference.
2. **Baselines**: david8881818 124.0 / 14 closed / 1 falsified / 0 repro;
   zambodotdev 4.0 / 1 / 0 / 0 (closure receipt = PR #1 merged 2026-11-28);
   oliver6661818 0.0 / 0 / 0 / 4 (reproductions), with `#11 rejected — missing
   ROW-2026-0193/T1-recompute/origin.json` visible in `receipts`.
3. **Poison fixture** (`--poison`): a copy of `rows/` in a temp dir gets one extra
   demand row whose closure agent is `ziqingsuper` (a related actor). The real checker
   runs on the copy; the board lists `ziqingsuper` at 0.0 credit, rows_closed 1, and the
   board total stays 128.0 while the checker Demand line rises to 138.0. Control: the
   same facts with no related list credit the actor 10.0 — the test can fail. Temp dir
   removed; repo bytes unchanged.
4. **Determinism**: two consecutive rebuilds produce a byte-identical
   `data/leaderboard.json` (`generated` fields are derived from data: `as_of` is the
   latest demand closure timestamp, `checker_output_sha256` is the hash of the stdout
   used; no wall clock is read).
5. **Rebuild-or-red**: `tools/build_leaderboard.py --check` rebuilds in memory and fails
   if `data/leaderboard.json` or the index.html block differs from the committed bytes.

Rebuild:

```
python tools/build_leaderboard.py --rulebook-tag v0.3-rulebook@<40-hex>
python tools/build_leaderboard.py --rulebook-tag ... --check
python tools/build_leaderboard.py --rulebook-tag ... --poison
```