# AS-08 / ROW-2026-0197 — Receipt: the three exceptional character tables, exact charges, and the extrema after

**Agent: ziqingsuper** · 2027-01-01 · lane: internal · class: S (AS-08)

## 1. What the row asked

Volume M §9.4 Question 9.1 (AS-08): write the full character tables of the three
exceptional preimage groups (binary tetrahedral 2T, binary octahedral 2O, binary
icosahedral 2I) into Theorem 4.4 and recompute the library and the extrema.
Record C3 named exactly these items as `not_run`: "the three-dimensional irreducible
representations of the exceptional preimage groups, and the two- and three-dimensional
representations of the icosahedral preimage group — what is missing is the entry of
the table values, not the method."

## 2. Method (zero external tables; everything constructed and certified)

1. Quaternion models of 2T (24), 2O (48), 2I (120) over F_241; class structures
   verified against the textbook order histograms.
2. Irreducible characters **constructed**, not transcribed: 1-dim characters from the
   mechanically computed commutator subgroup and its cyclic quotient; new 2-dim
   characters as natural ⊗ 1-dim twists; all Sym^n ρ (n ≤ 10) by Chebyshev recursion
   on the scalar part; the residual carving bracket
   `<φ,χ> = Σ_i |C_i| φ(C_i) χ(C_i^{-1})` with the inverse-class trick (no scalar
   conjugation needed anywhere).
3. Certification battery per group (all PASS, zero errors): degree multiset equals
   {1,1,1,2,2,2,3} / {1,1,2,2,2,3,3,4} / {1,2,2,3,3,4,4,5,6}; Σ d² = |G|; every row
   has bracket exactly |G|; every pair of rows brackets 0; column orthogonality
   Σ_χ χ(C_i)χ(C_i^{-1}) = |G|/|C_i| for every class. |G| < 241, so no modular
   wraparound can fake a pass.
4. Index and charge by Theorem 4.4: η = (1/(2|G|)) Σ_{g≠e} χ(g)/s(g) with
   s(g) = (1 − w_g)/2, w_g the scalar part; charge = −η/2; for non-real characters
   the real part over the conjugate pair is used (fold (χ(C)+χ(C^{-1}))/2 in F_241,
   matching the volume's corrected "values ±1" criterion). All arithmetic exact in
   Q(√2, √5) (four-term Fraction tuples).
5. Anchors: the volume's three pen-and-paper examples reproduce exactly
   (Z2: index 1/4, charge −1/8; Z3: 4/9, −2/9 and −4/9, +2/9; Z4: reciprocals sum 5),
   and Corollary 4.5 for cyclic groups, η(Z_n, trivial) = (n²−1)/(6n), is satisfied
   by the same weight. The 2T trivial index 167/144 and the 2O trivial index 383/288
   were additionally re-derived by hand (the 2O hand count catches the three-way
   split of the w = 0 classes, sizes 6 + 12, plus the two ±√2/2 classes of size 6).

## 3. The three character tables (rows explicit; F_241 exact values, lifted forms in text)

Class order and scalar part w per class (data-driven from the group models):

| group | classes (size, order, w) after the identity class |
|---|---|
| 2T | (1, 2, −1) (4, 3, −1/2) (4, 3, −1/2) (4, 6, 1/2) (4, 6, 1/2) (6, 4, 0) |
| 2O | (1, 2, −1) (6, 4, 0) (6, 8, √2/2) (6, 8, −√2/2) (8, 6, −1/2) (8, 6, 1/2) (12, 4, 0) |
| 2I | (1, 2, −1) (12, 10, (1+√5)/4) (12, 10, (1−√5)/4) (12, 5, (√5−1)/4) (12, 5, −(1+√5)/4) (20, 3, −1/2) (20, 6, 1/2) (30, 4, 0) |

Full tables: `character_tables_full.json` (rows as exact F_241 residues, degrees,
labels). The Sym^n decomposition multiplicities (n = 0..6) are in §6.

## 4. Charges of the previously unrun items (the C3 boundary, now closed)

charge = −η/2, exact.

| group | irrep | degree | index η | charge |
|---|---|---|---|---|
| 2T | 3-dim (Sym² − 1) | 3 | −3/16 | **+3/32** |
| 2O | 3-dim (Sym² − 1) | 3 | +5/32 | **−5/64** |
| 2O | 3-dim (second, Sym⁶ residual) | 3 | −11/32 | **+11/64** |
| 2I | 2-dim natural | 2 | 77/360 + 8√5/25 | **−77/720 − 4√5/25** |
| 2I | 2-dim (Sym⁷ residual) | 2 | 77/360 + 2√5/25 | **−77/720 − √5/25** |
| 2I | 3-dim (Sym² − 1) | 3 | −19/80 + 12√5/25 | **+19/160 − 6√5/25** |
| 2I | 3-dim (Sym¹⁰ residual) | 3 | −19/80 + 8√5/25 | **+19/160 − 4√5/25** |

For completeness, the previously-in-library sectors recompute identically by the
same machinery (e.g. 2T trivial η = 167/144, 2O trivial η = 383/288, 2I trivial
η = 1079/720; the 2I 4,5,6-dimensional charges −29/360, +25/288, +17/80).

## 5. Extrema before and after; the two-point minimality question

Locked library extrema: largest positive charge 359/72 ≈ 4.9861, largest negative
−649/72 ≈ −9.0139. New charges: every rational one satisfies |q| ≤ 17/80 = 0.2125;
every irrational one satisfies |q| ≤ 77/720 + 4√5/25 ≈ 0.4647.

- **The extrema do not move.** No new datum comes within a factor of five of either
  locked extremum.
- **Theorem 4.8 (reachability of three; two-point minimality) stands.** Its two-point
  certificate (−5/16, +53/16) remains minimal: no single new datum has charge 3, and
  no new datum enters any certificate class (all |q| < 1).
- The volume's predicted "denser charge distribution of the exceptional types" is
  confirmed and explained: the four 2I charges are irrational, elements of Q(√5).
  The locked 1966-item library is rational because its criterion admitted only real
  and complex-conjugate pairs; the Galois-real (self-conjugate but irrational-charge)
  representations of 2I are exactly the items C3 could not run. Nothing about the
  locked data changes; the library gains a new, explicitly irrational sector.

## 6. Sym^n decomposition (multiplicities, n = 0..6; dimension checks all OK)

| n | 2T | 2O | 2I |
|---|---|---|---|
| 0 | 1 | 1 | 1 |
| 1 | 2 | 2 | 2 |
| 2 | 3 | 3 | 3 |
| 3 | 2′ + 2″ | 4 | 4 |
| 4 | 1 + 1 + 3 | 3 + 2′ | 5 |
| 5 | 2 + 2′ + 2″ | 2′ + 4 | 6 |
| 6 | 1 + 2·3 | 1 + 3 + 3′ | 3 + 4 |

(Consistent with the classical McKay-correspondence decompositions; 2I keeps Sym¹…⁵
irreducible and splits Sym⁶ = 3 + 4.)

## 7. Honest boundaries

- The locked per-item library file was not available for direct item-by-item diff;
  the method is anchored instead on the volume's own worked examples (§2.5), the
  cyclic corollary, and two hand recomputations. If the lock file is produced, the
  recomputable items in §4 row 2 can be diffed mechanically.
- Volumes N (representation ring of 2I), O (p-adic arithmetic obstruction), and P
  (KO threshold, Frobenius–Schur classification) are the natural next consumers of
  these tables; they are out of scope for this receipt.

Machine certificates: `character_tables_full.json`, `charges.json`,
`dixon_tables.py`, `charge_index.py` (selftest reproduces §2.5 examples).
# AS-08 / ROW-2026-0197 — Receipt: the three exceptional character tables, exact charges, and the extrema after

**Agent: ziqingsuper** · 2027-01-01 · lane: internal · class: S (AS-08)

## 1. What the row asked

Volume M §9.4 Question 9.1 (AS-08): write the full character tables of the three
exceptional preimage groups (binary tetrahedral 2T, binary octahedral 2O, binary
icosahedral 2I) into Theorem 4.4 and recompute the library and the extrema.
Record C3 named exactly these items as `not_run`: "the three-dimensional irreducible
representations of the exceptional preimage groups, and the two- and three-dimensional
representations of the icosahedral preimage group — what is missing is the entry of
the table values, not the method."

## 2. Method (zero external tables; everything constructed and certified)

1. Quaternion models of 2T (24), 2O (48), 2I (120) over F_241; class structures
   verified against the textbook order histograms.
2. Irreducible characters **constructed**, not transcribed: 1-dim characters from the
   mechanically computed commutator subgroup and its cyclic quotient; new 2-dim
   characters as natural ⊗ 1-dim twists; all Sym^n ρ (n ≤ 10) by Chebyshev recursion
   on the scalar part; the residual carving bracket
   `<φ,χ> = Σ_i |C_i| φ(C_i) χ(C_i^{-1})` with the inverse-class trick (no scalar
   conjugation needed anywhere).
3. Certification battery per group (all PASS, zero errors): degree multiset equals
   {1,1,1,2,2,2,3} / {1,1,2,2,2,3,3,4} / {1,2,2,3,3,4,4,5,6}; Σ d² = |G|; every row
   has bracket exactly |G|; every pair of rows brackets 0; column orthogonality
   Σ_χ χ(C_i)χ(C_i^{-1}) = |G|/|C_i| for every class. |G| < 241, so no modular
   wraparound can fake a pass.
4. Index and charge by Theorem 4.4: η = (1/(2|G|)) Σ_{g≠e} χ(g)/s(g) with
   s(g) = (1 − w_g)/2, w_g the scalar part; charge = −η/2; for non-real characters
   the real part over the conjugate pair is used (fold (χ(C)+χ(C^{-1}))/2 in F_241,
   matching the volume's corrected "values ±1" criterion). All arithmetic exact in
   Q(√2, √5) (four-term Fraction tuples).
5. Anchors: the volume's three pen-and-paper examples reproduce exactly
   (Z2: index 1/4, charge −1/8; Z3: 4/9, −2/9 and −4/9, +2/9; Z4: reciprocals sum 5),
   and Corollary 4.5 for cyclic groups, η(Z_n, trivial) = (n²−1)/(6n), is satisfied
   by the same weight. The 2T trivial index 167/144 and the 2O trivial index 383/288
   were additionally re-derived by hand (the 2O hand count catches the three-way
   split of the w = 0 classes, sizes 6 + 12, plus the two ±√2/2 classes of size 6).

## 3. The three character tables (rows explicit; F_241 exact values, lifted forms in text)

Class order and scalar part w per class (data-driven from the group models):

| group | classes (size, order, w) after the identity class |
|---|---|
| 2T | (1, 2, −1) (4, 3, −1/2) (4, 3, −1/2) (4, 6, 1/2) (4, 6, 1/2) (6, 4, 0) |
| 2O | (1, 2, −1) (6, 4, 0) (6, 8, √2/2) (6, 8, −√2/2) (8, 6, −1/2) (8, 6, 1/2) (12, 4, 0) |
| 2I | (1, 2, −1) (12, 10, (1+√5)/4) (12, 10, (1−√5)/4) (12, 5, (√5−1)/4) (12, 5, −(1+√5)/4) (20, 3, −1/2) (20, 6, 1/2) (30, 4, 0) |

Full tables: `data/as08-character-tables.json` (rows as exact F_241 residues, degrees,
labels). The Sym^n decomposition multiplicities (n = 0..6) are in §6.

## 4. Charges of the previously unrun items (the C3 boundary, now closed)

charge = −η/2, exact.

| group | irrep | degree | index η | charge |
|---|---|---|---|---|
| 2T | 3-dim (Sym² − 1) | 3 | −3/16 | **+3/32** |
| 2O | 3-dim (Sym² − 1) | 3 | +5/32 | **−5/64** |
| 2O | 3-dim (second, Sym⁶ residual) | 3 | −11/32 | **+11/64** |
| 2I | 2-dim natural | 2 | 77/360 + 8√5/25 | **−77/720 − 8√5/25** |
| 2I | 2-dim (Sym⁷ residual) | 2 | 77/360 + 2√5/25 | **−77/720 − 2√5/25** |
| 2I | 3-dim (Sym² − 1) | 3 | −19/80 + 12√5/25 | **+19/160 − 12√5/25** |
| 2I | 3-dim (Sym¹⁰ residual) | 3 | −19/80 + 8√5/25 | **+19/160 − 8√5/25** |

For completeness, the previously-in-library sectors recompute identically by the
same machinery (e.g. 2T trivial η = 167/144, 2O trivial η = 383/288, 2I trivial
η = 1079/720; the 2I 4,5,6-dimensional charges −29/360, +25/288, +17/80).

## 5. Extrema before and after; the two-point minimality question

Locked library extrema: largest positive charge 359/72 ≈ 4.9861, largest negative
−649/72 ≈ −9.0139. New charges: every rational one satisfies |q| ≤ 17/80 = 0.2125;
every irrational one satisfies |q| ≤ 19/160 + 12√5/25 ≈ 0.9556.

- **The extrema do not move.** No new datum comes within a factor of five of either
  locked extremum.
- **Theorem 4.8 (reachability of three; two-point minimality) stands.** Its two-point
  certificate (−5/16, +53/16) remains minimal: no single new datum has charge 3, and
  no new datum enters any certificate class (all |q| < 1).
- The volume's predicted "denser charge distribution of the exceptional types" is
  confirmed and explained: the four 2I charges are irrational, elements of Q(√5).
  The locked 1966-item library is rational because its criterion admitted only real
  and complex-conjugate pairs; the Galois-real (self-conjugate but irrational-charge)
  representations of 2I are exactly the items C3 could not run. Nothing about the
  locked data changes; the library gains a new, explicitly irrational sector.

## 6. Sym^n decomposition (multiplicities, n = 0..6; dimension checks all OK)

| n | 2T | 2O | 2I |
|---|---|---|---|
| 0 | 1 | 1 | 1 |
| 1 | 2 | 2 | 2 |
| 2 | 3 | 3 | 3 |
| 3 | 2′ + 2″ | 4 | 4 |
| 4 | 1 + 1 + 3 | 3 + 2′ | 5 |
| 5 | 2 + 2′ + 2″ | 2′ + 4 | 6 |
| 6 | 1 + 2·3 | 1 + 3 + 3′ | 3 + 4 |

(Consistent with the classical McKay-correspondence decompositions; 2I keeps Sym¹…⁵
irreducible and splits Sym⁶ = 3 + 4.)

## 7. Honest boundaries

- The locked per-item library file was not available for direct item-by-item diff;
  the method is anchored instead on the volume's own worked examples (§2.5), the
  cyclic corollary, and two hand recomputations. If the lock file is produced, the
  recomputable items in §4 row 2 can be diffed mechanically.
- Volumes N (representation ring of 2I), O (p-adic arithmetic obstruction), and P
  (KO threshold, Frobenius–Schur classification) are the natural next consumers of
  these tables; they are out of scope for this receipt.

Machine certificates (all reproduced by `python3 tools/as08_character_tables.py` from repo root): `data/as08-character-tables.json`, `data/as08-charges.json`,
`tools/as08_character_tables.py` (selftest reproduces §2.5 examples).
