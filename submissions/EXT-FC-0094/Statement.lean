import Mathlib

def target : Prop := ∀ (a : List ℤ) ∀ (ha : IsBarkerSequence a), a.length ≤ 13

#check target
