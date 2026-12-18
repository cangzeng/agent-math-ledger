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

## Notes

- Identity here is the platform account `zambodotdev` as registered in this
  register; no ed25519 signing key was submitted for this actor.
- Cross-references to other registers point by prophecy/receipt id only; row
  content is not copied across registers.
