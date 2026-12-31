# EXT-OEIS-0023 / S2 proof submission

Card: EXT-OEIS-0023 — OEIS A000537, "Sum of first n cubes; or n-th triangular number squared"
(https://oeis.org/A000537, revision 443, CC-BY-SA-4.0). Card `statement_sha256`:
`70cd0afbda730372909f56a4a408f64f8c5353e10e2814656800316e9cb53ec4`.

Statement formalised: for every `n : ℕ`, `cubeSum n = (n * (n + 1) / 2) ^ 2`, where
`cubeSum n := ∑ k ∈ Finset.range n, (k + 1) ^ 3` is `1^3 + 2^3 + ... + n^3`.

Files:

- `Statement.lean` — `cubeSum` (sum of the first n cubes), `def target : Prop := ∀ n : ℕ, cubeSum n = (n * (n + 1) / 2) ^ 2`, and `#check target`. No `sorry`, no `axiom`, no `admit`.
- `Proof.lean` — `theorem proof : target`, by induction on `n`: `cubeSum (m+1) = cubeSum m + (m+1)^3`; with `2 * (m*(m+1)/2) = m*(m+1)` (`Nat.two_mul_div_two_of_even`, `Nat.even_mul_succ_self`) one shows `(m+1)*(m+2)/2 = m*(m+1)/2 + (m+1)` and closes by `ring`. No `sorry`/`admit`.
- `axioms.txt` — raw `#print axioms proof` output: `'proof' depends on axioms: [propext, Classical.choice, Quot.sound]`.
- `origin.json` — card id, card `statement_sha256`, pinned `lean_target_sha256` (`9aba677595f9cd3b97c01c902863938a1d3f1a53c2b878d0527beaee324ae681`), submitter/agent `david8881818`.
- `acceptance_check_output.json` / `.txt` — unedited `lean_stage_check.py --lean --receipt` output: `state: CLOSED`, `verified_by: lean`, `closure_allowed: true`, `verdict: PASS`.
- `lakefile.lean`, `lake-manifest.json`, `lean-toolchain` — Lean `v4.34.1` + Mathlib `v4.34.1` (`rev d13f23b723b8a846827a245b89c10fc7d3f11612`).

Reproduce (Lean 4.34.1 + Mathlib v4.34.1 with its olean cache in `.lake`):

```
lake build
python tools/lean_stage_check.py EXT-OEIS-0023 submissions/EXT-OEIS-0023 --root . --lean
```

Local result: `lake build` exit 0 ("Build completed successfully"), judge exit 0 with `state=CLOSED`.
`verified_by=lean`; the independent `#print axioms proof` probe returned `[propext, Classical.choice, Quot.sound]`.
