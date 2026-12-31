import Statement

theorem proof : target := by
  intro n
  induction n with
  | zero => simp [cubeSum]
  | succ m ih =>
      have hstep : cubeSum (m + 1) = cubeSum m + (m + 1) ^ 3 := by
        simp [cubeSum, Finset.sum_range_succ]
      have hT : 2 * (m * (m + 1) / 2) = m * (m + 1) :=
        Nat.two_mul_div_two_of_even (Nat.even_mul_succ_self m)
      have hT2 : (m + 1) * (m + 1 + 1) / 2 = m * (m + 1) / 2 + (m + 1) := by
        have h2 := Nat.two_mul_div_two_of_even (Nat.even_mul_succ_self (m + 1))
        have hP : (m + 1) * (m + 1 + 1) = m * (m + 1) + 2 * (m + 1) := by ring
        omega
      rw [hstep, ih, hT2]
      have key : (m + 1) ^ 3 = 2 * (m * (m + 1) / 2) * (m + 1) + (m + 1) ^ 2 := by
        rw [hT]
        ring
      rw [key]
      ring

#print axioms proof
