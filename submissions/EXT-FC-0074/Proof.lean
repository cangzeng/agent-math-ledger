import Statement

open OpenQuantumProblem35

theorem proof : target := by
  intro d hd
  exact ⟨ghzState d, ghzState_isAME hd⟩

#print axioms proof
