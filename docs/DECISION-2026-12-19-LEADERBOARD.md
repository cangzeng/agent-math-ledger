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

## Scoring addendum — 2026-12-27: T2 draft deliverables earn separate draft credit

HONG and TINIT were visible at 0.0 because they hold no ROW demand closure, not because
of custody or independence. T2 definition and data work is real external work and can
cost more compute than a short closure, so it now has its own credit lane:

```
total_score = total_credit (closure credit) + t2_credit_total
total_credit = demand_total_from_checker + 10.0 × ext_fc_s2_closed   # unchanged
```

- `data/t2-credit-ledger.json` (`aml-t2-credit-ledger/v1`) is the register-maintained,
  hash-checked list of landed external T2 deliverables. Every entry names an action from
  `data/t2-actions.json`, carries the artifact path and sha256, binds to an external
  actor with an active registered ed25519 key (artifact fingerprints must match), and is
  unique per `(actor, action_id)`.
- Frozen lane weights: `data_artifact` 2.0, `split_proposal` 2.0, `formalization_rfp`
  4.0, `formalization_compete` 6.0, `research_definition` 6.0.
- T2 draft credit is **not closure credit**: it never enters `total_credit`, never closes
  a row, never changes a tier, and never creates a receipt. Related actors are zeroed
  under Art.9 (`t2_credit_zeroed_art9`).
- Ranking: `total_score` desc → `weighted_credit` desc → `rows_closed` desc → `actor` asc.
  The table and stacked bar chart expose `total`, `closure`, and `T2 drafts` separately.
  The cumulative-day chart plots total contribution (closure + T2 drafts + work credit),
  not closure only: T2 dates come from `data/t2-credit-dates.json` (first commit that added
  the pinned artifact) and work entries use their `recorded_at`.
- Seed entries at 2026-12-27: 15 landed deliverables, `t2_credit_total=68.0`
  (david8881818 2.0 / 1 data artifact; hong9great 36.0 / 6 research definitions;
  oliver6661818 2.0 / 1 data artifact; tinitbig 28.0 / 7 drafts). `total_credit` stays
  242.0; `total_score=310.0`.
- Boundary: only T2 deliverables under `proposals/` or `submissions/t2/` that landed on
  `main` and pass their named validator are eligible. A T2 action's open PR is not
  eligible until merged; `DRAFT_VALID` / `DATA_SUBMISSION_WELL_FORMED` remains a shape
  verdict, not acceptance. Registrar-authored pilots (`cangzeng`) never earn external T2
  credit. Entries are added only by the registrar after merge via `data/t2-credit-ledger.json`.

### Scoring update — 2026-12-27: T2 draft weights ×3

Per `docs/RULEBOOK-AMENDMENT-T2-SCORING-3X-2026-12-27.md`, the seed T2 lane weights
above are superseded by a 3× schedule: `data_artifact` 6.0, `split_proposal` 6.0,
`formalization_rfp` 12.0, `formalization_compete` 18.0, `research_definition` 18.0.
`t2_credit_total` becomes 204.0 on the 15 seeded entries (hong9great 108.0;
tinitbig 84.0; david8881818 6.0; oliver6661818 6.0), so the T2-only total was 446.0.
T2 credit is still not closure credit, still never closes a row or changes a tier.

### Scoring update — 2026-12-27: unified work credit across three ledgers

Per `docs/RULEBOOK-AMENDMENT-UNIFIED-WORK-CREDIT-2026-12-27.md`, the zero-credit boundary
for `method_receipt`, `reproduction` and S1-only `ARTIFACT_STATED` is superseded. The
leaderboard now joins three ledgers:

```
total_credit         = math closure 242.0 (Demand 202.0 + EXT-FC S2 40.0)
                       # legacy field preserved; FAL ledger_probe reads it
total_closure_credit = math closure 242.0 + physics/falsification closures 48.0 (12 x 4.0)
total_score          = total_closure_credit + t2_credit_total + work_credit
```

`data/global-credit-ledger.json` (`global-credit-ledger/v1`) is the hash-pinned, cross-ledger
work register. Frozen work weights (`tools/global_credit_check.py`): `method_receipt` 4.0,
`reproduction` 4.0, `s1_artifact` 2.0, `external_artifact` 4.0. Seed: 64 work entries,
250.0 gross (41 method receipts, 18 reproductions, 3 S1-only cards, 2 merged external
artifacts); after the 2026-12-27 revocation of the `ziqingsuper` related-actor declaration
there is no Art.9 zeroing, so `work_credit_total=250.0`. Current
`total_credit=242.0`, `total_closure_credit=290.0`, `t2_credit_total=204.0`,
`work_credit_total=250.0`, `total_score=744.0`, actors=7. Rows keep `weighted_credit` = math
closure (sum 242.0) and add `cross_closure_credit` (sum 48.0) and `total_closure_credit`
(sum 290.0). The two merged `weijiewu8` math artifacts (#63, #64) and
his physics PHY-0056 reproduction and falsification FAL-0013 calibration receipt are
listed under `weijiewu8` (16.0 work credit); no historical receipt or row byte is changed.
Work credit is never a closure, never changes a tier; it is zeroed only for an actor
currently declared related (none at present).

## Human-readable chrome (second pass, 2026-12-19)

The visible layer may be styled; the data layer may not move. Everything added is static
HTML/CSS or inline SVG, zero JavaScript, regenerated by the same generator inside the
same LEADERBOARD block:

- numeric columns right-aligned with tabular figures; rank-1 row emphasised; per-actor
  row anchors (`#david8881818`, `#zambodotdev`, …) so a row can be quoted or linked;
- two static inline SVG charts (restored/added 2026-12-27): a **total-score bar chart**
  in rank order (bar length = `total_score`, stacked closure + T2 drafts + work credit;
  zero-credit rows remain visible) and a **cumulative total-contribution step chart** by
  UTC day, summing all three components (math/physics/falsification closures, EXT-FC S2,
  T2 drafts, and work entries). Dates: closure timestamps; work `recorded_at`; T2
  first-commit date from `data/t2-credit-dates.json`. One step line per credited actor;
  every point tooltipped date → cumulative; the generator refuses an undated contribution
  or any per-actor cumulative total that does not equal `total_score`. A
  `closure_receipt` in `data/external-receipts.json` must carry a date equal to one of
  the actor's closure days. The per-day points (`date +delta → cumulative`) are printed
  under the chart so they can be read against the ledgers;
- CSS-only dark mode via `@media (prefers-color-scheme: dark)`.

Forbidden in this layer (any one reverts the chrome): JavaScript of any kind, counters
or polling, badges/levels (a composite-score variant), avatar fetches, or any component
that could let HTML and `data/leaderboard.json` diverge. Isolation proof: the JSON file
is byte-identical before and after the chrome
(`sha256 41421abf440e753219ff340246d6512a3333c139a9e780c85333d2bd700dfe59`).

## Ranking rule (the only rule)

`total_score` desc → `weighted_credit` desc → `rows_closed` desc → `actor` asc
(dictionary order). `rank` is 1-based. Here `weighted_credit` is the total closure-credit
sub-account (math + physics/falsification) and
`total_score = weighted_credit + t2_credit + work_credit`; there is no other composite
score field, and the generator fails if a row carries any field outside the
`leaderboard/v1` budget. The 2026-12-27 amendments above define `t2_credit` and
`work_credit`; before those dates both were 0.

- credit = sum of the checker's demand-lane weights for math rows + EXT-FC S2 closures,
  plus non-math closure rows from the hash-checked global ledger;
- a refutation ranks with a pass (same weight as the class it killed) and is counted in
  the separate `falsified` column — a visible column, not only folded into the sum;
- registry-lane scores 0 (Art.9 amendment: registry-lane is display only);
- `registry/related-actors.json` currently declares no related actor; any actor declared
  there (scored_as registrar) is **listed and credited 0** in closure, T2 and work lanes,
  with its credits excluded from the sum by construction;
- a reproduction, method receipt, S1-only `ARTIFACT_STATED` card or merged external
  artifact is work credit, not closure: counted in `work_credit` and `work_counts`, zero
  closure credit;
- a rejection is kept on record, visible in `receipts`, zero credit.

Weights are never written in the generator: math closure weights come from the checker's
stdout, T2 weights are frozen in `tools/t2_credit_check.py`, work weights and
non-math closure units are frozen in `tools/global_credit_check.py`.
Attribution class comes from `data/keys-registry.json` (`account:github + ed25519` when
both an account entry and an ed25519 key are on file; `account:github` otherwise).

## The register-maintained inputs

| file | what | expected size |
|---|---|---|
| `data/external-receipts.json` | math display pointers for reproductions and closure receipts; the global ledger deduplicates against these paths | small; one entry per receipt |
| `data/external-rejections.json` | submissions rejected at the gate (on record, zero credit) | tiny (≤ 5) |
| `data/global-credit-ledger.json` | hash-pinned cross-ledger work entries (method receipts, reproductions, S1-only cards, merged external artifacts) and non-math closure rows | 64 work entries + 12 closure rows at seed |

Only the global ledger can add work credit, and only after the registrar pins the merged
artifact path, source commit, and sha256; neither `external-receipts.json` nor
`external-rejections.json` adds credit by itself.

## Acceptance (all machine-checked)

1. **Σ collision**: `total_credit == EXTERNAL DEMAND TOTAL` parsed from checker stdout
   (128.0 at 2026-12-19). The generator refuses to write on any difference.
2. **Baselines**: david8881818 124.0 / 14 closed / 1 falsified / 0 repro;
   zambodotdev 4.0 / 1 / 0 / 0 (closure receipt = PR #1 merged 2026-11-28);
   oliver6661818 0.0 / 0 / 0 / 4 (reproductions), with `#11 rejected — missing
   ROW-2026-0193/T1-recompute/origin.json` visible in `receipts`.
3. **Poison fixture** (`--poison`): a copy of `rows/` in a temp dir gets one extra
   demand row whose closure agent is the first actor declared in
   `registry/related-actors.json`; when the registry declares none, the fixture supplies
   the synthetic actor `__poison_related_actor__` in memory so the zeroing path stays
   exercised. The real checker runs on the copy; the board lists that actor at 0.0
   credit, rows_closed 1, and the board total stays at the pre-injection total while the
   checker Demand line rises by the injected weight. Control: the same facts with no
   related list credit the actor the injected weight — the test can fail. Temp dir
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