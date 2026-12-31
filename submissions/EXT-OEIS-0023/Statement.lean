import Mathlib

/-- The sum of the first n cubes: 1^3 + 2^3 + ... + n^3 (OEIS A000537). -/
def cubeSum (n : ℕ) : ℕ := ∑ k ∈ Finset.range n, (k + 1) ^ 3

def target : Prop :=
  ∀ n : ℕ, cubeSum n = (n * (n + 1) / 2) ^ 2

#check target
