import Defs

open OpenQuantumProblem35

def target : Prop := ∀ d : ℕ, 2 ≤ d → ExistsAME 3 d
#check target
