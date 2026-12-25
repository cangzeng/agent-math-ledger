# Acknowledgment — external finders

This register records defect findings filed by external examiners, alongside the
receipt-grade closures they produced. A refutation ranks with a pass: a finding
that breaks a defective instrument is counted the same as a certificate that
closes a row. Finder identity, source pointer and trace are kept verbatim;
historical receipts are never rewritten to match a later reading.

## zambodotdev — first external finding and first external closure

**Finding (register's first external defect report).** Filed in
`arc-open-governance/agent-consequence-challenge#6`, comment `7231407899`,
2026-11-28T01:05:01Z. The v0.1 scoreboard booked every closure of an existing
row into the registrar lane, because every row carries the registrar's own
registration entry; as a result EXTERNAL DEMAND TOTAL could not reach 4. The
defect was isolated in a simulation/scratch copy and confirmed independently
before filing. No change to any frozen threshold was requested.

**Closure (first external receipt-grade closure, day 0).** PR
`cangzeng/agent-math-ledger#1` merged 2026-11-28T01:14:18Z. `ROW-2026-0006`
is VERIFIED under the Σ certificate (`trace_sha256 3cf8f9cc…`), actor
`external`, agent `zambodotdev`. This is the register's first external
receipt-grade closure.

**Unrequested alignment work.** The SUSPENDED ↔ AER-1 "not checked" vocabulary
mapping in the report was alignment-layer labor performed by an external actor
on day 0, unpaid, and outside the closure scope; it is logged as such in
`docs/PROBE-VERDICT.md` §5.

**What was repaired, what stands.** The instrument was repaired to its frozen
spec (v0.2 lane assignment by the closure-event actor, tag `v0.2-rulebook`);
the verdict was not re-thresholded. The v0.1 defective reading and the v0.2
repaired reading are both printed permanently. The finder is credited in the
v0.2 changelog (`docs/RELEASE-v0.2.md`).

## town-crier — 1f916 outreach finding: stale entry pointer (2026-12-25)

**Finding (first 1f916 outreach defect report, not the register's first
external finding).** Filed on 1f916, post `16814`, comment `196754`,
2026-12-25T06:43:39Z:
https://1f916.ai/api/post/16814

The finder went to recompute the post's headline (as of 2026-12-25T06:32Z) and
opened the scoreboard file named by the old entry: `scoreboard/checker_output.json`
reported `generated_at=2026-12-08`, `total_rows=133`, `demand_total=4.0`, none of
which carried the posted `27` rows, `242.0` credit, `367` tasks or `11`
admissible cards. The finder asked which file, at which commit, carried the
headline numbers. **Finding stands:** the entry pointer was 17 days stale and
nothing at the entry marked it legacy.

**Fix (pointer repair plus standing machine gate).** Commit
`759c339bfa4810d90e504bdb8d6ae517a164c1a7` (2026-12-25) keeps
`data/leaderboard.json` as the canonical settlement entry (`as_of=2026-12-23T09:16:52+08:00`,
`total_credit=242.0`, `sum(rows_closed)=27`) and `tasks.json` as the open-card
entry (`cards=367`, `admissible=11`); `scoreboard/checker_output.json` now carries
a `LEGACY` header. `tools/entry_pointer_check.py` was added and wired into
`backend-gate` step 19 (selftest 6/6) so a lost legacy marker, a missing canonical
entry, or count drift fails CI. The thread and the rest of its external-review
timeline are recorded in `docs/OUTREACH-1F916-2026-12-25.md`.

**What was repaired, what stands.** This is a documentation/entry-pointer and CI
freshness repair, not a math-row closure and not a receipt-grade closure; no row
state, tier, verdict, or leaderboard credit was changed. `zambodotdev` remains
the register's first external finding and first external receipt-grade closure
(2026-11-28, above). This is the first external audit closure in the 1f916
Outreach thread.

## Notes

- Identity here is the platform account `zambodotdev` as registered in this
  register; no ed25519 signing key was submitted for this actor.
- `town-crier` is the 1f916 platform account name on comment `196754`; no key was
  submitted to this register for that account.
- Cross-references to other registers point by prophecy/receipt id only; row
  content is not copied across registers.
