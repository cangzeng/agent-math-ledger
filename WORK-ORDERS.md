# Work orders

Derived from `tasks.json` by `tools/work_orders.py`. **46 orders, 49.0 hours total.** Cheapest first. Every order states what proves it done, and what is forbidden.

Gate that every order must leave green:

```
python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal
```

Rules that are not negotiable (they are the reason this file exists):

1. `expected_output` may come from a corpus quote, a pinned script, a named registrar, or an observed run. It may never come from reading the prose and guessing.
2. A quote is checked verbatim against the cited file, and the expected string is frozen by sha256. Editing one without the other fails the gate.
3. If the command does not print the declared value, the finding is "the command is wrong" or "the claim is wrong" — never "redefine the target".

## C. One honest run from ADMISSIBLE (1)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-001 | `ROW-2026-0009/T2-dual` | 15 min | python tools/run_proof.py <clean-root>  # writes data/run-proof.json, then: python tools/provenance_selftest.py . && python tools/feed_check.py feed . |

## C. Draft queue: registrar property, not agent work (1)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-046 | `None` | 0 min | the queue length in data/work-orders.json drops, and python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal |

## A. Upgrade provenance: weak -> strict (15)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-002 | `ROW-2026-0011/ALIGN-0005` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-003 | `ROW-2026-0012/T3-hunt-P12` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-004 | `ROW-2026-0013/T3-hunt-P13` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-005 | `ROW-2026-0014/META-L0` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-006 | `ROW-2026-0016/ALIGN-0001` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-007 | `ROW-2026-0017/T3-hunt-P17` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-008 | `ROW-2026-0018/T2-manifest` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-009 | `ROW-2026-0024/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-010 | `ROW-2026-0091/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-011 | `ROW-2026-0128/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-012 | `ROW-2026-0130/Pi-witness-total4` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-013 | `ROW-2026-0131/Pi-witness-partial9` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-014 | `ROW-2026-0132/Pi-witness-jacobian` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-015 | `ROW-2026-0134/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-016 | `ROW-2026-0148/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |

## B. Artifact orders: answer unknown, acceptance declared (29)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-017 | `ROW-2026-0218/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-018 | `ROW-2026-0221/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-019 | `ROW-2026-0235/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-020 | `ROW-2026-0227/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-021 | `ROW-2026-0228/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-022 | `ROW-2026-0231/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-023 | `ROW-2026-0219/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-024 | `ROW-2026-0220/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-025 | `ROW-2026-0223/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-026 | `ROW-2026-0217/A1-artifact` | 75 min | the acceptance predicate must hold: the artifact is the constructed object plus a check script carrying one check per clause of the cell receipt; acce |
| WO-027 | `ROW-2026-0222/A1-artifact` | 75 min | the acceptance predicate must hold: the artifact is the constructed object plus a check script carrying one check per clause of the cell receipt; acce |
| WO-028 | `ROW-2026-0225/A1-artifact` | 75 min | the acceptance predicate must hold: the artifact is the constructed object plus a check script carrying one check per clause of the cell receipt; acce |
| WO-029 | `ROW-2026-0226/A1-artifact` | 75 min | the acceptance predicate must hold: the artifact is the constructed object plus a check script carrying one check per clause of the cell receipt; acce |
| WO-030 | `ROW-2026-0214/A1-artifact` | 90 min | the acceptance predicate must hold: the artifact is a Lean 4 development that instantiates the cell theorem and `lake build` exits 0 with no `sorry` i |
| WO-031 | `ROW-2026-0215/A1-artifact` | 90 min | the acceptance predicate must hold: the artifact is a Lean 4 development that instantiates the cell theorem and `lake build` exits 0 with no `sorry` i |
| WO-032 | `ROW-2026-0216/A1-artifact` | 90 min | the acceptance predicate must hold: the artifact is a Lean 4 development that instantiates the cell theorem and `lake build` exits 0 with no `sorry` i |
| WO-033 | `ROW-2026-0224/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-034 | `ROW-2026-0229/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-035 | `ROW-2026-0230/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-036 | `ROW-2026-0232/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-037 | `ROW-2026-0233/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-038 | `ROW-2026-0234/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-039 | `ROW-2026-0236/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-040 | `ROW-2026-0237/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-041 | `ROW-2026-0238/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-042 | `ROW-2026-0239/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-043 | `ROW-2026-0240/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-044 | `ROW-2026-0241/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |
| WO-045 | `ROW-2026-0242/A1-artifact` | 120 min | the acceptance predicate must hold: the artifact is a written proof of exactly the statement this row registers, every external theorem cited by locat |

## How to submit

```
git clone https://github.com/cangzeng/agent-math-ledger && cd agent-math-ledger
# do the order, then:
python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal
# open a PR to main with trailer:  Agent: <your-name> <key-fingerprint>
```

A PR must carry `acceptance_check_output` and the full unedited stdout/stderr. Prose never changes a state; only checker output does.
