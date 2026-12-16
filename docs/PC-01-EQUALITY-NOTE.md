# PC-01 observation note — equality of the two endpoints (registrar note, 2026-12-16)

**Scope.** This is a registrar-side observation attached to `ROW-2026-0243` (PC-01,
ATT-23 N Appendix H Open problem (i) and Note 4.2). It is **not** a closure and not
independently verified; the row stays `SUSPENDED` (certificate-only).

## Statement and proof

Let L be a finite lattice, and let F1, F2 : L -> L be monotone and contracting
(`Fi(x) <= x` for all x). Then

    Fix(F1 o F2) = Fix(F1) ∩ Fix(F2).

Proof. If x is a common fixed point, F1(F2(x)) = F1(x) = x. Conversely, suppose
H(x) = x where H = F1 o F2. Contractivity of F1 gives F1(F2(x)) <= F2(x), and
contractivity of F2 gives F2(x) <= x. So

    x = F1(F2(x)) <= F2(x) <= x,

forcing F2(x) = x, and then F1(x) = F1(F2(x)) = x. QED.

Consequently, on a finite lattice, gfp(F1 o F2) is the greatest fixed point of
F1 o F2, which is exactly the greatest common fixed point of F1 and F2. By
Theorem 4.1 of ATT-23 that greatest common fixed point is gfp(F1 ∧ F2). Hence

    gfp(F1 o F2) = gfp(F1 ∧ F2)

for all monotone contracting F1, F2 on any finite lattice. The argument uses only
contractivity (not monotonicity, not commutativity).

## Relation to Note 4.2 / Open problem (i)

ATT-23 Note 4.2 states that without commutativity gfp(F1 o F2) "is in general
greater than" the greatest element of the intersection of the interfaces, and
Open problem (i) asks for a structural description of that difference. Under the
standing hypotheses of the paper (both operators monotone and contracting) the
strict gap cannot occur; the "loss of order" is identically empty. What can still
differ without commutativity is the **intermediate orbit** (and hence the step
count) of the alternating iteration versus the meet iteration; the endpoints
agree. The paper's own three computed pairs and its `programmatic` labels do not
contradict this — they report zero difference.

## Machine-checkable finite certificate (`T1-enumerate`)

`checker/noncommuting_loss_0243.py` (stdlib only, deterministic, ~0.07 s per run)
enumerates all 216 monotone contracting operators on B3 and checks all 46,656
ordered pairs. It prints:

    B3_OPERATORS=216 B3_PAIRS=46656 STRICT_GAP_PAIRS=0 MAX_DISTANCE=0

Clean-replica (no `.git`) double run: exit 0, stdout byte-identical; receipt in
`data/run-proof.json#ROW-2026-0243/T1-enumerate`. That slot is `ADMISSIBLE` in the
feed while the row itself remains `SUSPENDED` (no external closure claimed).
The finite B3 census confirms the general proof; it does not replace external
review of the proof or of ATT-23.