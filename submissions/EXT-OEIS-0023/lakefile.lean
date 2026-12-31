import Lake
open Lake DSL

package s2_oeis23

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.34.1"

@[default_target]
lean_lib Statement where
  roots := #[`Statement]

@[default_target]
lean_lib Proof where
  roots := #[`Proof]
