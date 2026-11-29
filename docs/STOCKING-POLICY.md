# STOCKING-POLICY.md — standing inventory discipline

STATUS: active as inventory policy, frozen 2026-11-29.
This is **not** treatment of a fired hypothesis. It is the standing shape of the shelf.
No policy here promotes a row, changes a certificate, or performs outreach.

## 1. Light cells (weekly small batch)

- Duration target: 15–30 minutes per cell.
- Sources: hash checks, scoreboard recomputation, format audits, corpus-anchor verification.
- Cadence: small weekly batches by the registrar; batch size stays small enough that
  a single batch cannot dominate the scoreboard.
- Closure credit follows the existing certificate rules. Registrar-authored closure is
  recorded in the registrar lane, never in demand.

## 2. Heavy cells (idle-triggered decomposition)

- Trigger: a row has been idle for more than 30 days without a closure event.
- Action: decompose the heavy cell into per-variant sub-cells, with anchors taken from
  the public corpus and an explicit `refutation_shape` on each variant.
- The parent row is not silently rewritten. Variant rows are registered as new rows;
  any relation to the parent must be a typed edge or an explicit history note.
- No promotion: decomposition creates inventory, not a verdict.

## 3. Boundaries

- Inventory action only. No outreach, no reply campaigns, no social posting.
- A hypothesis remedy does not fire merely because this policy is active.
- Anything that changes a frozen rulebook, a pinned checker, or certificate semantics
  goes through Article 5 and the cutover calendar, not through this policy.
