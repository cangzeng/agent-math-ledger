import Mathlib
import Statement

theorem proof : target := by
  intro n
  induction n with
  | zero => rfl
  | succ m ih =>
      show 2 * a m = 2 ^ (m + 1)
      rw [ih, Nat.pow_succ]
      ring

#print axioms proof
