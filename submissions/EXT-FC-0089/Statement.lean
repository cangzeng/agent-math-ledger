import Mathlib

open Finset

namespace Erdos494

noncomputable def prodMultiset (A : Finset ℂ) (k : ℕ) : Multiset ℂ :=
  ((A.powersetCard k).val.map (fun s => s.prod id))

end Erdos494

def target : Prop :=
  ∃ (A B : Finset ℂ), 3 < A.card ∧ A.card = B.card ∧ (0 : ℂ) ∉ A ∧ (0 : ℂ) ∉ B ∧
    Erdos494.prodMultiset A 3 = Erdos494.prodMultiset B 3 ∧ A ≠ B

#check target
