import Mathlib

def target : Prop :=
  ¬ ∃ n : ℕ, ∃ m : ℕ, m ≥ n + 3 ∧
    (4 : ℚ) = (∏ i ∈ Finset.Icc 1 3, (m + i)) / (∏ i ∈ Finset.Icc 1 3, (n + i))

#check target
