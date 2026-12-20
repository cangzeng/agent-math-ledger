# EXT-FC-0075 / S2 proof submission

Card: EXT-FC-0075 (`Erdos399.erdos_399.variants.cambie`), Google DeepMind Formal Conjectures pinned at `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`.

Files:
- `Statement.lean`: `def target : Prop := ∀ {n x y : ℕ}, x.Coprime y → 1 < x * y → n ! ≠ x ^ 4 + y ^ 4`, with `#check target`.
- `Proof.lean`: `theorem proof : target := by ...` (Cambie's mod-8 argument; complete proof, no `sorry`).
- `origin.json`: card id, statement sha256, and pinned `lean_target_sha256`.
- `axioms.txt`: `#print axioms proof` output: `[propext, Classical.choice, Quot.sound]`.
- `acceptance_check_output.json` / `.txt`: unedited judge output with `state: CLOSED`, `verified_by: lean`, `closure_allowed: true`.
- `lakefile.lean`, `lake-manifest.json`, `lean-toolchain`: Lean 4.34.1 + Mathlib v4.34.1 build pin.

Reproduce (Lean 4.34.1 + Mathlib v4.34.1; in this directory):

```
lake build
lake env lean AxiomsCheck.lean   # or: #print axioms proof
python /path/to/repo/tools/lean_stage_check.py EXT-FC-0075 . --root /path/to/repo --lean
```

The submission was compiled locally with Lean 4.34.1 and Mathlib cache; judge returned exit 0 and CLOSED.
