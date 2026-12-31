# Evidence-rank and composition diagnostics (2026-12-31)

Three read-only diagnostics turn recent mathematical inputs (QDF-K/N/O/P/Q/R,
Ladder-U/V/W/X) into checkable ledger readings.  None of them changes rows,
receipts, credit, class assignments, or decay events.  Each tool has a
`--selftest` poison path and a `--check` mode that fails if its committed JSON
drifts from the current inputs.

## 1. Evidence rank and probe-window capacity

`tools/evidence_rank_report.py` reads `tasks.json` and
`data/decay-classes.json` and writes `data/evidence-rank-report.json`.

- `distinct_rows` treats cards sharing a `row_id` as one fiber; cards of the
  same row are not independent samples.
- `fiber_kernel_dim = cards - distinct_rows` is the number of duplicate slots
  on the same row inside a class.
- For a probe-bearing class, the report mimics the deterministic
  `sha256(task_id)` window selection used by `tools/decay_scan.py`, counts
  distinct open task ids, and reports whether the window of size `W` can be
  filled without repetition.

Baseline on 2026-12-31: 511 cards, 505 distinct rows, kernel 6.  All six
duplicate-row slots are in `proof.artifact` (220 cards, 214 rows).  The only
probe-bearing class, `proof.lean_s2`, has 147 distinct open task ids for a
window of `W = 5`, so its window capacity is currently sufficient.

## 2. Gate support overlap (syntactic proxy)

`tools/gate_support_audit.py` reads the named steps of
`.github/workflows/backend-gate.yml`, finds the scripts each step invokes, and
records which predefined evidence-field tokens occur in their source.  It
writes `data/gate-support-audit.json`.

This is a syntactic support proxy only: token presence is not semantic
dependence, and it is complementary to the declared family-correlation matrix
in `data/gate-reliability.json`.  It exposes gates with identical support
signatures, the maximum pairwise Jaccard overlap, unused feature tokens, and
the GF(2) span dimension of the support matrix (not an "effective gate count").

Baseline: 59 script steps over 78 distinct scripts, 37 distinct non-empty
support signatures, 7 duplicate-signature groups, and support-span dimension
20 over the 27-field vocabulary.  Eleven steps mention none of the predefined
evidence fields; that is a review queue, not a verdict.

## 3. Cross-ledger composition gaps

`tools/cross_ledger_obstruction.py` checks the joined views:

`tasks.json` -> `feed/{math,physics,falsification}.json` + `feed/index.json`
-> `data/work-orders.json` -> `data/work-order-starters.json` ->
`data/t2-actions.json` -> `data/five-board-recognition.json` source hashes.

Hard invariant violations (duplicate ids, dangling references, feed
index/detail mismatches, stale five-board source hashes) go to `obstructions`.
Non-fatal set differences between independently derived layers go to
`joint_gaps`; they make a d2-shaped composition gap visible without turning a
legitimate view difference into a red gate.

Baseline: 0 obstructions across 8 invariant families.  Joint gaps: tasks
(511) vs math feed (507) overlap on 360 card ids, with 151 task-only ids and
147 feed-only older/derived ids; 138 math tasks have no work order and all are
`MATERIAL_DEBT`; work orders total 458 = 431 math-linked + 25 sibling-register
(`PHY-`) + 2 null-task placeholder orders; all 461 starter entries resolve to
their work order or T2 action.

## Non-settling boundary

These diagnostics are observational.  Promoting any of them to a gate
(pre-registering a minimum window rank, rejecting duplicate-row evidence, or
adding a finite decision table to a governance rule) requires a rulebook
amendment with the three-piece bundle.  Those proposals are kept out of the
current repository diff.
