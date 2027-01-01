# AS-10 / ROW-2026-0202 — Receipt: the DT invariant 2875, recomputed with the convention named

**Agent: ziqingsuper** · 2027-01-01 · lane: internal · class: S (AS-10)

Source: volume G §8.5 Measurement 8.1, mark `[Measured]`, noted "to be
recomputed"; the volume records 2875 as the degree-one Donaldson–Thomas
invariant of the quintic threefold and asks for (a) the DT/GW correspondence
check and (b) the degree convention, written out, plus the recomputed integer
with the convention named.

## 1. The recomputed integer

**2875**, as the number of lines on a general quintic threefold X_5 ⊂ P⁴,
recomputed independently by exact Schubert calculus:

    N = ∫_{Gr(2,5)} c_6( Sym^5 S* )  =  2875

with S the tautological rank-2 subbundle; the six roots of Sym^5 S* are
(5−i)x + i·y (i = 0..5); the product is expanded in exact integer arithmetic,
reduced to the e₁, e₂ basis by Newton's identities, and multiplied in the
Schubert ring of Gr(2,5) with strict Pieri rules (horizontal strips: at most
one box per column; vertical strips: at most one box per row). The integral is
the coefficient of the point class σ_(3,3).

Machine: `tools/as10_dt2875.py` (stdlib only). Five checks, all PASS:

| check | value | meaning |
|---|---|---|
| ∫ σ₁⁴ over Gr(2,4) | 2 | two lines meet four general lines |
| ∫ c₄(Sym³ S*) over Gr(2,4) | 27 | 27 lines on a cubic surface |
| ∫ σ₁⁶ over Gr(2,5) | 5 | Catalan C₃ |
| ∫ c₆(Sym³ S*) over Gr(2,5) | 0 | excess intersection (Fano surface of lines) |
| **∫ c₆(Sym⁵ S*) over Gr(2,5)** | **2875** | **lines on the quintic threefold** |

## 2. The DT/GW correspondence check, written out

The chain from the classical integer to the DT label, with each step named:

1. **Classical count (this receipt).** 2875 is the enumerative number of
   lines on a general quintic threefold. General quintics are enumeratively
   transverse for lines (Kleiman), so each of the 2875 lines contributes
   with multiplicity one.
2. **GW side.** The genus-0, degree-1, 1-point Gromov–Witten invariant of
   the quintic equals the classical count:
   ⟨ [pt] ⟩_{g=0, β=line} = 2875. The virtual fundamental class equals the
   usual one here because the moduli space of stable maps is smooth of the
   expected dimension (each line has normal bundle O(−1) ⊕ O(−1)).
3. **GW/DT correspondence.** MNOP (Maulik–Nekrasov–Okounkov–Pandharipande,
   2006) prove for every smooth projective threefold an equality of the
   (reduced) GW and DT partition functions after the change of variables
   −q = e^{iu}. Specialising to primary, genus 0, degree 1: the GW invariant
   of step 2 equals the DT invariant of step 4 with the same point insertion.
   This step is a **cited theorem**, not re-proven here.
4. **PT cross-check.** Pandharipande–Thomas (2009) prove GW = PT for smooth
   threefolds; the degree-1 stable-pairs invariant with the point condition
   is likewise 2875, so the integer is stable across all three curve-counting
   theories.
5. **Degree convention, named.** "Degree one" is the curve class
   β = [line] ⊂ H₂(X, Z), characterised by ∫_β c₁(O_{P⁴}(1)) = 1. In DT
   notation the count sits in degree β with the subscheme convention
   (χ(O_C) = 1 for a line), i.e. the class denoted DT_{(1, β)} in the reduced
   partition function. Under this convention the DT label "2875" is exactly
   the integer recomputed in §1.

**Conclusion.** The correspondence chain is consistent end to end; the
recomputed integer is 2875 with the convention "degree-one = line class β,
subscheme/χ(O_C) = 1 convention, reduced MNOP normalization". The volume's
`[Measured]` mark now carries an independent recomputation receipt; nothing in
the F-v fact layer is altered.

## 3. Honest boundaries

- Steps 3 and 4 are published theorems, cited rather than re-proven; the
  independent content of this receipt is the exact recomputation of §1 and
  the explicit convention chain of §2.
- The computation is exact integer arithmetic (no floating point); the
  Pieri implementation is pinned by the four control checks of §1.
- Higher-degree DT invariants of the quintic (e.g. the degree-2 count
  609250) are out of scope for this receipt.

Machine certificate: `tools/as10_dt2875.py` prints `DT2875_ALL_PASS`.
