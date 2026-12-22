import Mathlib
import Statement

open Finset
open Erdos494

namespace Erdos494Counterexample

noncomputable def z : ℂ := (1 / 2 : ℝ) + (Real.sqrt 3 / 2 : ℝ) * Complex.I

lemma sqrt3_sq : (Real.sqrt 3) ^ 2 = 3 := by
  rw [sq, Real.mul_self_sqrt (by norm_num)]

lemma sqrt3_pos : 0 < Real.sqrt 3 := Real.sqrt_pos.2 (by norm_num)

lemma z_sq : z ^ 2 = z - 1 := by
  apply Complex.ext
  · simp [pow_two, Complex.mul_re, z]; nlinarith [sqrt3_sq]
  · simp [pow_two, Complex.mul_im, z]; nlinarith [sqrt3_sq]

lemma z_cube : z ^ 3 = -1 := by
  calc z ^ 3 = z * z ^ 2 := by ring
    _ = z * (z - 1) := by rw [z_sq]
    _ = z ^ 2 - z := by ring
    _ = (z - 1) - z := by rw [z_sq]
    _ = -1 := by ring

lemma z_pow4 : z ^ 4 = -z := by
  calc z ^ 4 = z * z ^ 3 := by ring
    _ = z * (-1) := by rw [z_cube]
    _ = -z := by ring

lemma z_pow5 : z ^ 5 = 1 - z := by
  calc z ^ 5 = z ^ 2 * z ^ 3 := by ring
    _ = (z - 1) * (-1) := by rw [z_sq, z_cube]
    _ = 1 - z := by ring

lemma z_pow6 : z ^ 6 = 1 := by
  calc z ^ 6 = (z ^ 3) ^ 2 := by ring
    _ = (-1) ^ 2 := by rw [z_cube]
    _ = 1 := by norm_num

lemma z_pow7 : z ^ 7 = z := by
  calc z ^ 7 = z ^ 6 * z := by ring
    _ = 1 * z := by rw [z_pow6]
    _ = z := by ring

lemma z_pow9 : z ^ 9 = -1 := by
  calc z ^ 9 = (z ^ 3) ^ 3 := by ring
    _ = (-1) ^ 3 := by rw [z_cube]
    _ = -1 := by norm_num

lemma prodMultiset_map_fin4 (f : Fin 4 ↪ ℂ) :
    prodMultiset (Finset.univ.map f) 3 =
      ({f 0 * f 1 * f 2, f 0 * f 1 * f 3, f 0 * f 2 * f 3, f 1 * f 2 * f 3} : Multiset ℂ) := by
  rw [prodMultiset, Finset.powersetCard_map]
  have huniv : (Finset.univ : Finset (Fin 4)).powersetCard 3 =
      ({ ({0, 1, 2} : Finset (Fin 4)), {0, 1, 3}, {0, 2, 3}, {1, 2, 3} } : Finset (Finset (Fin 4))) := by
    decide
  rw [huniv, Finset.map_val]
  simp only [Multiset.map_map, Function.comp_def]
  have hprod : ∀ s : Finset (Fin 4), ((mapEmbedding f).toEmbedding s).prod id = ∏ i ∈ s, f i := by
    intro s
    simp [mapEmbedding, Finset.prod_map]
  simp_rw [hprod]
  have hval : (({ ({0, 1, 2} : Finset (Fin 4)), {0, 1, 3}, {0, 2, 3}, {1, 2, 3} } : Finset (Finset (Fin 4))).val : Multiset (Finset (Fin 4))) =
      (Multiset.ofList [({0,1,2} : Finset (Fin 4)), {0,1,3}, {0,2,3}, {1,2,3}]) := by
    decide
  rw [hval]
  simp [Finset.prod_insert, Finset.prod_singleton, mul_assoc]
  rfl

lemma z_re : z.re = 1 / 2 := by simp [z]
lemma z_im : z.im = Real.sqrt 3 / 2 := by simp [z]
lemma z2_re : (z ^ 2).re = -1 / 2 := by rw [z_sq]; simp [z]; norm_num
lemma z2_im : (z ^ 2).im = Real.sqrt 3 / 2 := by rw [z_sq]; simp [z]
lemma z3_re : (z ^ 3).re = -1 := by rw [z_cube]; simp
lemma z3_im : (z ^ 3).im = 0 := by rw [z_cube]; simp
lemma z4_re : (z ^ 4).re = -1 / 2 := by rw [z_pow4]; simp [z]; norm_num
lemma z4_im : (z ^ 4).im = -Real.sqrt 3 / 2 := by rw [z_pow4]; simp [z]; ring

noncomputable def fA : Fin 4 ↪ ℂ where
  toFun := ![1, z, z ^ 2, z ^ 4]
  inj' := by
    intro i j h
    fin_cases i <;> fin_cases j
    all_goals try rfl
    all_goals
      dsimp at h
      exfalso
      have hr := congrArg Complex.re h
      have hi := congrArg Complex.im h
      simp only [Complex.one_re, Complex.one_im, z_re, z_im, z2_re, z2_im, z4_re, z4_im] at hr hi
      linarith [sqrt3_pos]

noncomputable def fB : Fin 4 ↪ ℂ where
  toFun := ![1, z ^ 2, z ^ 3, z ^ 4]
  inj' := by
    intro i j h
    fin_cases i <;> fin_cases j
    all_goals try rfl
    all_goals
      dsimp at h
      exfalso
      have hr := congrArg Complex.re h
      have hi := congrArg Complex.im h
      simp only [Complex.one_re, Complex.one_im, z2_re, z2_im, z3_re, z3_im, z4_re, z4_im] at hr hi
      linarith [sqrt3_pos]

lemma fA_zero : fA 0 = 1 := rfl
lemma fA_one : fA 1 = z := rfl
lemma fA_two : fA 2 = z ^ 2 := rfl
lemma fA_three : fA 3 = z ^ 4 := rfl
lemma fB_zero : fB 0 = 1 := rfl
lemma fB_one : fB 1 = z ^ 2 := rfl
lemma fB_two : fB 2 = z ^ 3 := rfl
lemma fB_three : fB 3 = z ^ 4 := rfl

lemma univ_map_fA : (Finset.univ.map fA : Finset ℂ) = ({1, z, z ^ 2, z ^ 4} : Finset ℂ) := by
  ext x
  simp only [Finset.mem_map, Finset.mem_univ, true_and, Finset.mem_insert, Finset.mem_singleton]
  constructor
  · rintro ⟨i, rfl⟩
    fin_cases i
    · exact Or.inl fA_zero
    · exact Or.inr (Or.inl fA_one)
    · exact Or.inr (Or.inr (Or.inl fA_two))
    · exact Or.inr (Or.inr (Or.inr fA_three))
  · rintro (rfl | rfl | rfl | rfl)
    · exact ⟨0, fA_zero⟩
    · exact ⟨1, fA_one⟩
    · exact ⟨2, fA_two⟩
    · exact ⟨3, fA_three⟩

lemma univ_map_fB : (Finset.univ.map fB : Finset ℂ) = ({1, z ^ 2, z ^ 3, z ^ 4} : Finset ℂ) := by
  ext x
  simp only [Finset.mem_map, Finset.mem_univ, true_and, Finset.mem_insert, Finset.mem_singleton]
  constructor
  · rintro ⟨i, rfl⟩
    fin_cases i
    · exact Or.inl fB_zero
    · exact Or.inr (Or.inl fB_one)
    · exact Or.inr (Or.inr (Or.inl fB_two))
    · exact Or.inr (Or.inr (Or.inr fB_three))
  · rintro (rfl | rfl | rfl | rfl)
    · exact ⟨0, fB_zero⟩
    · exact ⟨1, fB_one⟩
    · exact ⟨2, fB_two⟩
    · exact ⟨3, fB_three⟩

lemma prodA : prodMultiset (Finset.univ.map fA) 3 = ({-1, 1 - z, 1, z} : Multiset ℂ) := by
  rw [prodMultiset_map_fin4]
  change ({(1 : ℂ) * z * z ^ 2, 1 * z * z ^ 4, 1 * z ^ 2 * z ^ 4, z * z ^ 2 * z ^ 4} : Multiset ℂ) =
    ({-1, 1 - z, 1, z} : Multiset ℂ)
  have h1 : (1 : ℂ) * z * z ^ 2 = -1 := by rw [show (1:ℂ) * z * z ^ 2 = z ^ 3 by ring, z_cube]
  have h2 : (1 : ℂ) * z * z ^ 4 = 1 - z := by rw [show (1:ℂ) * z * z ^ 4 = z ^ 5 by ring, z_pow5]
  have h3 : (1 : ℂ) * z ^ 2 * z ^ 4 = 1 := by rw [show (1:ℂ) * z ^ 2 * z ^ 4 = z ^ 6 by ring, z_pow6]
  have h4 : z * z ^ 2 * z ^ 4 = z := by rw [show z * z ^ 2 * z ^ 4 = z ^ 7 by ring, z_pow7]
  rw [h1, h2, h3, h4]

lemma prodB : prodMultiset (Finset.univ.map fB) 3 = ({-1, 1 - z, 1, z} : Multiset ℂ) := by
  rw [prodMultiset_map_fin4]
  change ({(1 : ℂ) * z ^ 2 * z ^ 3, 1 * z ^ 2 * z ^ 4, 1 * z ^ 3 * z ^ 4, z ^ 2 * z ^ 3 * z ^ 4} : Multiset ℂ) =
    ({-1, 1 - z, 1, z} : Multiset ℂ)
  have h1 : (1 : ℂ) * z ^ 2 * z ^ 3 = 1 - z := by rw [show (1:ℂ) * z ^ 2 * z ^ 3 = z ^ 5 by ring, z_pow5]
  have h2 : (1 : ℂ) * z ^ 2 * z ^ 4 = 1 := by rw [show (1:ℂ) * z ^ 2 * z ^ 4 = z ^ 6 by ring, z_pow6]
  have h3 : (1 : ℂ) * z ^ 3 * z ^ 4 = z := by rw [show (1:ℂ) * z ^ 3 * z ^ 4 = z ^ 7 by ring, z_pow7]
  have h4 : z ^ 2 * z ^ 3 * z ^ 4 = -1 := by rw [show z ^ 2 * z ^ 3 * z ^ 4 = z ^ 9 by ring, z_pow9]
  rw [h1, h2, h3, h4]
  show ((1 - z) ::ₘ 1 ::ₘ z ::ₘ (-1) ::ₘ 0 : Multiset ℂ) = (-1) ::ₘ (1 - z) ::ₘ 1 ::ₘ z ::ₘ 0
  rw [Multiset.cons_swap z (-1), Multiset.cons_swap (1:ℂ) (-1), Multiset.cons_swap (1 - z) (-1)]


theorem proof : target := by
  refine ⟨Finset.univ.map fA, Finset.univ.map fB, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · simp
  · simp
  · intro h
    simp only [Finset.mem_map, Finset.mem_univ, true_and] at h
    obtain ⟨i, hi⟩ := h
    fin_cases i <;> dsimp at hi
    · have : (1 : ℂ) = 0 := by rw [← fA_zero]; exact hi
      norm_num at this
    · have hre := congrArg Complex.re hi
      rw [fA_one, z_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
    · have hre := congrArg Complex.re hi
      rw [fA_two, z2_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
    · have hre := congrArg Complex.re hi
      rw [fA_three, z4_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
  · intro h
    simp only [Finset.mem_map, Finset.mem_univ, true_and] at h
    obtain ⟨i, hi⟩ := h
    fin_cases i <;> dsimp at hi
    · have : (1 : ℂ) = 0 := by rw [← fB_zero]; exact hi
      norm_num at this
    · have hre := congrArg Complex.re hi
      rw [fB_one, z2_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
    · have hre := congrArg Complex.re hi
      rw [fB_two, z3_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
    · have hre := congrArg Complex.re hi
      rw [fB_three, z4_re, Complex.zero_re] at hre
      linarith [sqrt3_pos]
  · simpa only [univ_map_fA, univ_map_fB] using prodA.trans prodB.symm
  · intro hAB
    have hzA : z ∈ (Finset.univ.map fA : Finset ℂ) := by
      rw [univ_map_fA]; simp
    have hzB : z ∈ (Finset.univ.map fB : Finset ℂ) := by
      rw [← hAB]; exact hzA
    rw [univ_map_fB] at hzB
    simp only [Finset.mem_insert, Finset.mem_singleton] at hzB
    rcases hzB with h | h | h | h
    · have hre := congrArg Complex.re h
      rw [z_re, Complex.one_re] at hre; linarith
    · have hre := congrArg Complex.re h
      rw [z_re, z2_re] at hre; linarith
    · have hre := congrArg Complex.re h
      rw [z_re, z3_re] at hre; linarith
    · have hre := congrArg Complex.re h
      rw [z_re, z4_re] at hre; linarith

#print axioms proof

