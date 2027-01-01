# The three-piece paradigm: named definition + pinned value + examination hook

**Anchor:** CLA-G (2026-10-12, Constraint Language at the Arithmetic Layer G) -
every arithmetic incarnation of the three operators is registered as a three-piece
set: candidate definition, proved support, examination hook. The composite
conjecture is decided within its trajectory but globally undecided - the
examination hook names the boundary of what is decidable.

**Rule:** the T2/WO deliverable shape is not a local quirk of this register. It is
the standard form for registering an operator in mathematics: a named definition
(the candidate), a pinned value (the proved support or the pinned hash), and an
examination hook (the checker or the test that can break it).

**Why this matters to external contributors:** when you submit a proposal in this
shape, you are using the same form that the constraint-network literature uses to
register an arithmetic incarnation of an operator. The three pieces are not
bureaucracy; they are the minimal structure that makes an operator checkable.

**Precedent:** the WO pin (statement + sha256 + checker) is exactly this three-piece
form. The S1/S2 split in the Lean lane is the same form applied to formal proof:
S1 pins the statement (candidate definition), S2 pins the proof (proved support),
and the #print axioms probe is the examination hook.

**Boundary:** a three-piece submission that lacks any piece is not a valid
candidate - it is a fragment, and fragments do not enter the ledger.
