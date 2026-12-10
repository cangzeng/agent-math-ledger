# Ratification: who may turn a draft slot into an open one

A **draft slot** is a sentence transcribed from a row's `refutation_shape`. It is readable,
it carries no command, and a closure filed against it does not count.

`tools/ratify.py` is the only path from `draft` to `open`. It refuses on evidence, not on
trust. A slot is promoted only if all four hold:

1. `pinned_command` is non-null and resolves to a file in this repository;
2. `expected_output` declares an exit code and at least one value the command must print
   (a hash, a residue, or an exact string) — so a stranger can check the closure without
   reading the transcript;
3. the acceptance clause is decidable by that command (the tool classifies this itself);
4. `ratified_by` differs from `derived_by`, or the promotion is recorded as
   `single_signer: true` and counted separately.

Anything else is refused with the reason recorded in `data/ratification-report.json`.

## What the 114 slots actually are

| class | n | what it would take |
|---|---|---|
| RECOMPUTE | 10 | a command whose recomputation can contradict a stated value — but see below |
| REFUTATION | 28 | a **search domain plus a verifier predicate**, not a fixed command |
| JUDGEMENT | 76 | a human reading the artefact; no machine predicate exists |

**0 of 114 are promotable today**, and not because nobody signed. None of them carries a
`pinned_command` or an `expected_output`, and 104 of 114 could not use a fixed expected
output even if a command were written: their acceptance is *"some input on which the claim
fails"*, and the failing input is unknown by construction.

The 10 RECOMPUTE slots are the same shape — "a recomputation that contradicts the stated
power / interval / verdict". A baseline computation is not a closure; only a contradicting
one is.

## The structural gap this exposes

The register's gate says *only checker output changes a state*, and it requires one
`pinned_command` with one declared `expected_output`. That gate cannot express a
refutation-shaped slot at all. Such slots need a third type:

```
slot_type: refutation_harness
search_domain: <what to enumerate>      # rows, families, configurations, scales
verifier:      <predicate that decides "this candidate refutes"> |
expected_output: "REFUTES <candidate-id>" or "NO_REFUTATION_GIVEN <n> candidates searched"
```

With that type, a closure is still mechanical: the harness prints REFUTES plus the candidate
that passed the verifier, and the register can check it by re-running the same harness. Until
this type exists, promoting these slots to `open` would only relabel debt as debt-with-a-signature
— the exact failure this register was built to prevent.

## Signing

`ratify.py --by "<name> <key-fingerprint>"` records the promoter. Signing a slot whose
evidence is missing is refused before the name is written, so a signature cannot manufacture
admissibility.
