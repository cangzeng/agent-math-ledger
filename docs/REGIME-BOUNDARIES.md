# Regime boundaries: statistics are regime-local, never cross-regime

**Anchor:** ENM (2026-10-04, Essential Non-Ergodicity Methodology) - when a formal
system evolves endogenously (state-space reconstruction, constraint rewiring,
replacement of the descriptive framework), standard ergodicity collapses. The
evolution operators divide into three levels: measure update (adjustment of a
probability measure within a fixed structure), dynamical operation (replacement of
a transition operator or sampling realization within a fixed structure), and
structural reconstruction (replacement of the structure itself).

**Rule:** every amendment to the rulebook is a regime boundary. The three levels
of change are:

1. **Measure update** (parameter/threshold adjustment): ordinary PR, no regime change.
2. **Dynamical operation** (checker implementation replacement, same-semantics
   refactor): ordinary PR, no regime change.
3. **Structural reconstruction** (row definition, rule semantics, credit formula):
   GOV amendment - this changes the regime.

**Statistics discipline:** metrics computed across a regime boundary must carry
an explicit regime label. A credit score under v0.2 and a credit score under v0.3
are not comparable unless the comparison is labeled as cross-regime. An
unlabeled cross-regime conclusion is a misreading (F-v class).

**Precedent:** this is the same discipline as citation case 9 (H-indexed
statistics): a reading taken under an old regime is not invalidated, but it must
not be pooled with readings from the new regime without an explicit label.

**Enforcement status:** normative rule only; no mechanism is wired yet. The
status.json generator does not currently carry a regime field. Any published
comparison across amendments must name the regimes being compared; mechanical
enforcement is follow-up work, to be recorded as a debt entry rather than
assumed here.
