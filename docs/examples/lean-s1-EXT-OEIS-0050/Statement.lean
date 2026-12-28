import Mathlib

def oddSeq (n : ℤ) : ℤ := 2 * n + 1

def target : Prop :=
  (∀ n : ℤ, oddSeq (-1 - n) = -oddSeq n) ∧
  (∀ n : ℤ, oddSeq (n + 1) = oddSeq n + 2)

#check target
