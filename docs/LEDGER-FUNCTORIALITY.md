# Ledger functoriality: operations must preserve the credit/hash functors

**Anchor:** SCN-K (2026-10-24, Sheaf Constraint Networks K) - the three operators
(condensation, splitting, reconnection) commute with the five-cell vertices; a
natural transformation between constraint-network categories must preserve the
arithmetic invariants, spectra, and stability readings.

**Rule:** every ledger operation (split / merge / rewire) is an operator on the
constraint network. Credit and hashes are invariant functors. Before any operation
is admitted, three conditions must hold:

1. **Credit conservation**: the sum of child credits equals the parent credit
   (no credit is created or destroyed by the operation).
2. **Hash continuity**: child obligations derive from the parent's pinned value
   (the obligation chain is not broken by the operation).
3. **Obligation inheritance**: no unresolved obligation of the parent disappears
   (every open obligation is either inherited by a child or explicitly discharged).

If any condition cannot be satisfied, the operation is downgraded to
"new-registration + provenance-note" and must not claim continuity.

**Precedent:** the 0209 split into C1(T0) and C2(T2) satisfies all three
conditions and is the registered compliant form.

**Enforcement status:** normative rule only; no mechanism is wired yet. The
split template does not currently carry these three checkboxes and intake does
not yet mechanically refuse a failing split. Wiring those checks is follow-up
work, to be recorded as a debt entry rather than assumed here.
