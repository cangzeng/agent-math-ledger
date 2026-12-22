# EXT-FC-0089 / S2 proof submission

Card: EXT-FC-0089 (`Erdos494.erdos_494.variants.product`), Google DeepMind Formal Conjectures pinned at `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`.

Files:
- `Statement.lean`: target `∃ (A B : Finset ℂ), 3 < A.card ∧ A.card = B.card ∧ (0 : ℂ) ∉ A ∧ (0 : ℂ) ∉ B ∧ Erdos494.prodMultiset A 3 = Erdos494.prodMultiset B 3 ∧ A ≠ B`, with `#check target`.
- `Proof.lean`: `theorem proof : target := by ...` (explicit counterexample with `z = (1 + sqrt(-3))/2` satisfying `z^3 = -1`, `z^6 = 1`; complete, no `sorry`).
- `origin.json`: card id, statement sha256, and pinned `lean_target_sha256`.
- `axioms.txt`: `#print axioms proof` output: `[propext, Classical.choice, Quot.sound]`.
- `acceptance_check_output.json` / `.txt`: unedited judge output with `state: CLOSED`, `verified_by: lean`, `closure_allowed: true`.
- `lakefile.lean`, `lake-manifest.json`, `lean-toolchain`: Lean 4.34.1 + Mathlib v4.34.1 build pin.

Reproduce (Lean 4.34.1 + Mathlib v4.34.1; in this directory):

```
lake build
python /path/to/repo/tools/lean_stage_check.py EXT-FC-0089 . --root /path/to/repo --lean
```

The submission was compiled locally with Lean 4.34.1 and Mathlib cache; judge returned exit 0 and CLOSED.
