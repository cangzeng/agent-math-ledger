# EXT-OEIS-0007 / S2 proof submission

Card: EXT-OEIS-0007 — OEIS A000079, "Powers of 2: a(n) = 2^n."
(https://oeis.org/A000079, revision 963, CC-BY-SA-4.0). Card `statement_sha256`:
`bf3957c629de3dc0ba0df1c210d6e7d41f4394c0837269c4a9d4ec33e91442dd`.

S2 completion on the already-landed S1 statement (Statement.lean unchanged, its
`lean_target_sha256` remains `903f5e3be47e6e8820837dbc18c0b148a924660e926242720e20706a46c1fe58`):
`a : Nat -> Nat` with `a 0 = 1`, `a (n+1) = 2 * a n`; `target : Prop` is
`forall n : Nat, a n = 2 ^ n`.

Files:

- `Statement.lean` — unchanged S1 statement (`a`, `def target : Prop := ...`, `#check target`).
- `Proof.lean` — `theorem proof : target`: induction on `n`; base `rfl`; step `show 2 * a m = 2 ^ (m + 1)`, rewrite `ih` and `Nat.pow_succ`, close by `ring`.
- `axioms.txt` — raw `#print axioms proof` output: `'proof' depends on axioms: [propext]`.
- `lakefile.lean`, `lake-manifest.json`, `lean-toolchain` — Lean v4.34.1 + Mathlib v4.34.1 pins.
- `origin.json` — card id, card `statement_sha256`, `lean_target_sha256`, submitter/agent/fingerprint.
- `acceptance_check_output.json` / `.txt` — raw `tools/lean_stage_check.py --lean` output.
