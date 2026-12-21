# PROOF — ROW-2026-0221 / AS-12 phase-identity sign recomputation (2026-12-21)

External artifact by GitHub account `david8881818` (ed25519 fingerprint `6218916f7b98130c8e4c7c58b8584cb4fe990fea8ebcd4a2bd546ad8079e8320`).

## Scope

This closes the `ROW-2026-0221/A1-artifact` work order for **AS-12 Sign of the phase identity** (volume G §8.7 register item seven; §8.6 blocking clause three). It is an independent recomputation of the sign of the phase identity used in Theorem 4.2, not a reuse of the earlier derivation and not a claim about the volume's global thesis.

## Orientation convention (written down before computation)

For nonzero complex numbers `Z(E)=a+bi` and `Z(F)=c+di`, define the signed phase form

\[
s(E,F) := \operatorname{Im}\!\bigl(Z(E)\,\overline{Z(F)}\bigr)=bc-ad.
\]

- An ordered pair `(E,F)` is **positive** iff `s(E,F) > 0`.
- The pair lies on the **wall** iff `s(E,F) = 0`.
- The zero locus is unoriented; the sign is attached to the ordered pair.

This is the convention `Im(Z(E)\overline{Z(F)}) >= 0` read in the stated direction for semistability; swapping the arguments reverses the sign (checked below).

## Target identity and sign

The identity recomputed is

\[
\operatorname{Im}\!\bigl(Z(E)\overline{Z(F)}\bigr)
= \operatorname{Im} Z(E)\,\operatorname{Re} Z(F)
  - \operatorname{Re} Z(E)\,\operatorname{Im} Z(F)
= bc-ad
= -\det\begin{pmatrix} a & c \\ b & d \end{pmatrix}.
\]

The identity's magnitude/zero locus is not the issue under test; the sign relative to the declared orientation is.

## Bounded declared domain

All ordered pairs of nonzero Gaussian integers `(a+bi, c+di)` with `a,b,c,d ∈ {-2,-1,0,1,2}`. There are `25 - 1 = 24` nonzero vectors per side, hence `24 × 24 = 576` ordered pairs. All arithmetic is exact integer arithmetic; no floating point, no network, stdlib only.

## Recomputed steps and pass/fail

Run `python checker/phase_identity_0221.py` (exit code `0`); every step printed `PASS`:

1. **Orientation convention and trichotomy** — every pair gets exactly one sign in `{-1,0,+1}`: `negative=248`, `zero=80`, `positive=248` (sum `576`). `PASS`.
2. **Imaginary-part identity** — direct `Im(z1 * conj(z2))` equals `Im(E)Re(F) - Re(E)Im(F)` on all `576` pairs. `PASS`.
3. **Determinant sign** — `Im(z1 * conj(z2)) = -det[[a,c],[b,d]]` and `sign(Im) = -sign(det)` on all `576` pairs. `PASS`.
4. **Wall criterion** — `s(E,F) = 0` iff `ad = bc` iff the two nonzero vectors have the same phase; `80` wall pairs. `PASS`.
5. **Antisymmetry and orientation reversal** — swapping `(E,F)` reverses the sign; simultaneous complex conjugation of both arguments reverses the sign while preserving the real part, on all `576` pairs. `PASS`.
6. **Orientation-only separation** — simultaneous conjugation preserves the real part and the modulus product `|Z(E)|²|Z(F)|²` while flipping only the sign, on all `576` pairs. `PASS`.
7. **Signed witnesses** — `(1,0),(0,1)` gives `Im=-1` (negative); its swap `(0,1),(1,0)` gives `Im=+1` (positive); wall pair `(1,1),(2,2)` gives `Im=0`; `(1,0),(1,0)` gives `Im=0`. `PASS`.

Final line: `RESULT: PHASE_IDENTITY_SIGN_RECOMPUTED`.

## Reproducibility anchors

- Checker: `checker/phase_identity_0221.py`
- Checker sha256: `50dfb5cedb48d872996bdcdee578c690b137d2e69c3018935c82b3b2cbd765e0`
- Pinned command: `python checker/phase_identity_0221.py`
- Exit code: `0`
- Stdout sha256 (two independent runs byte-identical): `b027b681363b67caf0d22690ee544832f51fdd6e23fe69901d2dbe1172dc9c2f`
- Verdict line: `RESULT: PHASE_IDENTITY_SIGN_RECOMPUTED`

## Non-claim note

A wrong sign would refute the wall-structure support while leaving the identity's magnitude untouched; the reverse is also kept separate here. This receipt verifies the sign convention and identity on a declared bounded domain for AS-12; it does not turn the volume's research programme into a theorem.