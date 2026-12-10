# Ratification: who may turn a draft slot into an open one

A **draft slot** is a sentence transcribed from a row's `refutation_shape`. It is readable,
it carries no command, and a closure filed against it does not count.

`tools/ratify.py` is the only path from `draft` to `open`, and it promotes on evidence the
tool can check itself, not on a signature.

## Certificate slots

Promoted only if a `pinned_command` exists, an `expected_output` names an exit code and a
value, the acceptance is decidable by that command, and `ratified_by` differs from
`derived_by` (or the promotion is recorded as `single_signer`).

## Refutation harness slots

Promoted only if the harness has a spec, a verifier, **and its selftest rejects the injected
bad candidates**. A verifier that accepts everything proves nothing, so `SELFTEST_OK` is the
evidence a promotion is recorded against.

```
python3 tools/ratify.py .            # writes data/ratification-report.json, then persists
python3 tools/refute.py <ROW-ID>     # run a harness: RECEIPT_OK | REFUTES | NO_REFUTATION_GIVEN
python3 tools/refute.py <ROW-ID> --selftest
```

## Current state

| | n |
|---|---|
| promoted (harness with passing selftest) | 4 |
| declared harness, verifier unwritten | 6 |
| refutation-shaped, needs a harness | 28 |
| human reading, no machine predicate | 76 |

110 of 114 remain refused. The 6 declared ones each name what they are blocked on
(`blocked_on` in `data/derived-slots.json`), which is a real definition from the volume — not
a promise.

A signature cannot manufacture admissibility: `ratify.py` refuses before it writes a name.
