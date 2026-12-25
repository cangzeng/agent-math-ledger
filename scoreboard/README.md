# scoreboard/

> **LEGACY (2026-12-25):** This directory documents the v0.3-checker static board and its generator; its input `checker_output.json` is the 2026-12-08 snapshot, retained for provenance. The current settlement view is `data/leaderboard.json` (`as_of` field), open cards are in `tasks.json`, and the root `index.html` is built from `data/leaderboard.json`.

The read-only settlement scoreboard (CUTOVER H3 / run sheet S7.1).

One rule: **it is generated, never edited.** An edited page is a claim; a regenerated page is a
reading.

## Build

```text
python scoreboard/build_scoreboard.py --probe
python scoreboard/build_scoreboard.py --rulebook-tag v0.3-rulebook@<40-hex> --commit <40-hex>
```

- `--probe` is the dry run available today: the rulebook is not frozen and no v0.3 tag exists, so
  the build satisfies the FROZEN gate with a temporary copy whose only difference is the marker.
  The page then carries a visible *Dry run* banner and a `mode` field, and refuses to look like a
  cutover record.
- The second form is the real one, usable from 2026-12-05. It runs the shipped checker against the
  shipped rulebook and records the tag and commit.

The build writes `index.html` only if the checker reaches `CHECKER v0.3-MERGED DONE.`. A rejected
gate or a truncated run produces no page at all — a page built from a failed run would be a
reading of nothing.

## What the page may contain

Nothing the checker did not print. Weights are imported from the checker module
(`WEIGHTS`), lane totals and per-row weights are parsed out of its stdout, and the raw stdout is
embedded verbatim as the receipt. There is no scoring code in this directory, on purpose: a second
implementation of the score is a second source of truth, and the whole point of one instrument is
that there is only one.

## Verify

```text
python scoreboard/verify_scoreboard.py
```

Seven checks, each able to fail:

| check | what it refuses |
|---|---|
| V1 | a row triple that differs from the checker's, or a different order (an order that follows weight is a ranking) |
| V2 | a row on the page the checker never printed |
| V3 | a lane total that is not verbatim |
| V4 | a weights table that drifted from `WEIGHTS` |
| V5 | a decimal in prose outside the weights/totals set — the fabricated-metric case |
| V6 | any external request or script: no `http(s)://`, no `src=`, no `@import`, no `<script>`, no network API |
| V7 | a page that does not declare its mode or does not state the day-0 entry |

V6 is the structural half of Art. 15. The forbidden-organs clause is not enforced by good taste; it
is enforced by the page being unable to phone anything or to hold a counter, and by a check that
says so.

## Poison

```text
python scoreboard/poison_scoreboard.py
```

Six mutations, each of which must be caught by the check named beside it: a fabricated row, a
tampered row weight, a tampered total, a fabricated prose metric, an external script tag, a weight
table drift. The page is restored byte-identically afterwards and the restore is hashed. A
verifier without a poison suite is a verifier that has never been shown to fail.

## Known limits, stated rather than discovered later

- V5 sweeps **decimals only**. An integer dropped into prose ("17 papers") would pass. The rows
  table is covered by V1/V2, which are exact; prose is covered only for the metric-shaped tokens
  that actually carry a score.
- V1–V4 depend on the checker's print format. If the checker's output format changes, the verifier
  fails loudly rather than silently agreeing — that is the intended direction of breakage.
- `index.html` **is committed** as a dry-run snapshot (carries a visible *Dry run* banner and a
  `mode` field). It is not a cutover record; the real build runs from 2026-12-05 with the frozen
  rulebook tag. The committed copy will be regenerated at cutover; until then it serves as a
  format preview, not a reading.
