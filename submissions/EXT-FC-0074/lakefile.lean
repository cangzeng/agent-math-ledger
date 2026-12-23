import Lake
open Lake DSL

package s2_0075

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.34.1"

@[default_target]
lean_lib Defs where
  roots := #[`Defs]

@[default_target]
lean_lib Statement where
  roots := #[`Statement]

@[default_target]
lean_lib Proof where
  roots := #[`Proof]
