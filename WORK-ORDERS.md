# Work orders

Derived from `tasks.json` by `tools/work_orders.py`. **163 orders, 174.8 hours total.** Cheapest first. Every order states what proves it done, and what is forbidden.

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
| WO-162 | `None` | 0 min | the queue length in data/work-orders.json drops, and python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal |

## A. Upgrade provenance: weak -> strict (12)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-053 | `ROW-2026-0011/ALIGN-0005` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-054 | `ROW-2026-0012/T3-hunt-P12` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-055 | `ROW-2026-0013/T3-hunt-P13` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-056 | `ROW-2026-0014/META-L0` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-057 | `ROW-2026-0016/ALIGN-0001` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-058 | `ROW-2026-0017/T3-hunt-P17` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-059 | `ROW-2026-0024/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-060 | `ROW-2026-0091/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-061 | `ROW-2026-0128/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-062 | `ROW-2026-0132/Pi-witness-jacobian` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-063 | `ROW-2026-0134/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |
| WO-064 | `ROW-2026-0148/DERIVED-01` | 30 min | the same command still exits 0, and ' + CHECK + ' prints PROBLEMS 0 with this card at provenance_tier=strict in tasks.json |

## B. Artifact orders: answer unknown, acceptance declared (46)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-065 | `ROW-2026-0218/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-066 | `ROW-2026-0221/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-067 | `ROW-2026-0235/A1-artifact` | 30 min | the acceptance predicate must hold: the artifact is one run of the stated computation over a bounded, declared domain, with script, bounds, stdout and |
| WO-068 | `ROW-2026-0227/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-069 | `ROW-2026-0228/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-070 | `ROW-2026-0231/A1-artifact` | 40 min | a PR containing the reading plus acceptance_check_output; a registrar rules on it. It never enters the runnable denominator. |
| WO-071 | `ROW-2026-0219/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-072 | `ROW-2026-0220/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-073 | `ROW-2026-0223/A1-artifact` | 45 min | the acceptance predicate must hold: the artifact is a table whose columns are declared here, one line per construction or branch, a non-empty source c |
| WO-074 | `ROW-2026-0243/A1-artifact` | 60 min | the acceptance predicate must hold: artifacts: a reproducible check on the witness plus a written argument establishing the structural claim; or a the |
| WO-075 | `ROW-2026-0245/A1-artifact` | 60 min | the acceptance predicate must hold: either a written proof that M(n) = 1 + g(n−2) for all n, or an explicit control network with exactly counted µ(N)  |
| WO-076 | `ROW-2026-0249/A1-artifact` | 60 min | the acceptance predicate must hold: A proof determining the average-case tight query complexity of each of the three interfaces O, M and M+ under the  |
| … | 34 more | | full list: `data/work-orders.json` |

## E. External index, S1: state the target (no proof yet) (51)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-002 | `EXT-OEIS-0001` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0001 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-003 | `EXT-OEIS-0002` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0002 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-004 | `EXT-OEIS-0003` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0003 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-005 | `EXT-OEIS-0004` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0004 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-006 | `EXT-OEIS-0005` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0005 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-007 | `EXT-OEIS-0006` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0006 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-008 | `EXT-OEIS-0007` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0007 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-009 | `EXT-OEIS-0008` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0008 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-010 | `EXT-OEIS-0009` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0009 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-011 | `EXT-OEIS-0010` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0010 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-012 | `EXT-OEIS-0011` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0011 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-013 | `EXT-OEIS-0012` | 25 min | python tools/lean_stage_check.py EXT-OEIS-0012 <submission_dir> --root .  # exit 0 only on CLOSED |
| … | 39 more | | full list: `data/work-orders.json` |

## E. External index, S2: prove it (S1 alone is not closure) (51)

| # | card | effort | what proves it done |
|---|---|---|---|
| WO-094 | `EXT-OEIS-0001` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0001 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-095 | `EXT-OEIS-0002` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0002 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-096 | `EXT-OEIS-0003` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0003 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-097 | `EXT-OEIS-0004` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0004 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-098 | `EXT-OEIS-0005` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0005 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-099 | `EXT-OEIS-0006` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0006 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-100 | `EXT-OEIS-0007` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0007 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-101 | `EXT-OEIS-0008` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0008 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-102 | `EXT-OEIS-0009` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0009 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-103 | `EXT-OEIS-0010` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0010 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-104 | `EXT-OEIS-0011` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0011 <submission_dir> --root .  # exit 0 only on CLOSED |
| WO-105 | `EXT-OEIS-0012` | 90 min | python tools/lean_stage_check.py EXT-OEIS-0012 <submission_dir> --root .  # exit 0 only on CLOSED |
| … | 39 more | | full list: `data/work-orders.json` |

## F. Standing order, frozen until trigger (E-quantum-SLH-1)

Post-quantum receipts: integrate SLH-DSA (FIPS 205) across the pipeline — **480 min of work, none of it to be started now.**

* trigger: TS-key-07 (data/machine-guardedness.json): NIST transition timetable change OR integer factorisation / discrete log actually done on a quantum machine OR the Base chain starting its own PQC migration
* proves it done: FIPS 205 KAT vectors all pass; every signature carries an algorithm id (slh-dsa-sha2-128s and friends); the verifier accepts both ed25519 and slh-dsa receipts by dispatching on sig_alg; the hybrid format is defined and merged into the keys-registry schema; a receipt signed under the old algorithm still verifies.
* forbidden: Writing one line of SLH-DSA implementation before the trigger. Early work here is debt, not defence: it changes formats nobody is attacking yet.

## How to submit

```
git clone https://github.com/cangzeng/agent-math-ledger && cd agent-math-ledger
# do the order, then:
python tools/provenance_selftest.py . && python tools/feed_check.py feed . ../phy ../fal
# open a PR to main with trailer:  Agent: <your-name> <key-fingerprint>
```

A PR must carry `acceptance_check_output` and the full unedited stdout/stderr. Prose never changes a state; only checker output does.
