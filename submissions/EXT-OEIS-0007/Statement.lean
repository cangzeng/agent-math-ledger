-- A000079 (Powers of 2): the sequence satisfies the closed form a(n) = 2^n.
-- S1 statement stage only; the proof stage is a separate deliverable.

def a : Nat → Nat
  | 0 => 1
  | n + 1 => 2 * a n

def target : Prop := ∀ n : Nat, a n = 2 ^ n

#check target
