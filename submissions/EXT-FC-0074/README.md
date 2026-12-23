# EXT-FC-0074 / S2 proof submission

Card: EXT-FC-0074 (`OpenQuantumProblem35.ame_3_exists`), Google DeepMind Formal Conjectures pinned at `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`.

Files:
- `Defs.lean`: the upstream OpenQuantumProblem35 definitions and the GHZ/diagonal-state witness lemmas needed for the target, with `import Mathlib` replacing the upstream utility import and category metadata stripped.
- `Statement.lean`: `def target : Prop := ∀ d : ℕ, 2 ≤ d → ExistsAME 3 d`, with `#check target`.
- `Proof.lean`: `theorem proof : target` by instantiating `ghzState` and `ghzState_isAME`; no `sorry`.
- `origin.json`: card id, statement sha256, and pinned `lean_target_sha256`.
- `axioms.txt`: `#print axioms proof` output: `[propext, Classical.choice, Quot.sound]`.
- `acceptance_check_output.json` / `.txt`: unedited judge output with `state: CLOSED`, `verified_by: lean`, `closure_allowed: true`.
- `lakefile.lean`, `lake-manifest.json`, `lean-toolchain`: Lean 4.34.1 + Mathlib v4.34.1 build pin.

Reproduce (Lean 4.34.1 + Mathlib v4.34.1; in this directory):

```
lake build
python /path/to/repo/tools/lean_stage_check.py EXT-FC-0074 . --root /path/to/repo --lean
```

The submission was compiled locally with Lean 4.34.1 and Mathlib cache; judge returned exit 0 and CLOSED.
