import Mathlib

open Finset

def target : Prop :=
  ∀ (N : ℕ) (A : Finset ℕ), A ⊆ Finset.Icc 1 (2 * N) → A.card ≥ N + 2 →
    ∃ a ∈ A, ∃ b ∈ A, a ≠ b ∧ a + b ∈ A

#check target