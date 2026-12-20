import Mathlib

open Nat

def target : Prop := ∀ {n x y : ℕ}, x.Coprime y → 1 < x * y → n ! ≠ x ^ 4 + y ^ 4

#check target
