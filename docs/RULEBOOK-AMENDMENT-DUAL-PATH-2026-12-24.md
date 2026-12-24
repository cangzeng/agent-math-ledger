# RULEBOOK AMENDMENT — Dual-path promotion for judgment checkers (2026-12-24)

- Status: `ACTIVE` (registrar decision, 2026-12-24)
- Scope: judgment-class checkers in `agent-math-ledger`: decomposition proposals
  (`tools/decomposition_check.py`), Program containers (`tools/programs_check.py`), and the
  method gate (`tools/method_gate.py`).
- Does not touch: `docs/CHANNEL-CONSTITUTION.md`, any row state, `certificate_status`,
  `closure_allowed`, credit/demand accounting, official shard tables, reservations, or CP pricing.
- Companion files: `data/dual-path-registry.json`, `tools/dual_path_check.py`,
  `tools/decomposition_check_alt.py`, `fixtures/dual-path/decomposition/`,
  `receipts/meta/dual-path-decomposition.json`, and this amendment.

## D-1 Principle: terminal rights require two independent implementations

A judgment-class checker may not be the sole basis on which a lane acquires terminal rights.
Before a lane receives any state-changing finality (`VERIFIED` / `FALSIFIED` / `CLOSED`, an
`OFFICIAL` shard table, `closure_allowed=true`, or an equivalent final authority), the lane must
hold a registered dual-path certificate:

1. two implementation files with distinct bytes and distinct paths;
2. the second implementation must not import the first, and the first must not import the second;
3. no shared non-stdlib helper module; the two implementations declare different algorithm
   descriptions;
4. both implementations run the same frozen canned corpus and produce byte-identical
   canonical stdout and the same exit code on every case;
5. both stdout SHA-256 values are recorded per case in
   `receipts/meta/dual-path-<lane>.json`.

`tools/dual_path_check.py` is the machine gate for these conditions. The mechanical independence
screen (file/hash identity, import graph, shared imports, declared algorithm labels, line-level
source similarity ≤ 0.90) is a filter against skin changes, not a proof of semantic independence;
the registrar still reads the algorithm descriptions before relying on a certificate.

## D-2 Terminal-rights state and current registry

`data/dual-path-registry.json` records, for each lane, its `terminal_rights`
(`none | OFFICIAL | CLOSURE | STATE_CHANGE`) and dual-path status (`CERTIFIED | SINGLE_PATH`).
Current state:

| lane | terminal_rights | dual-path | note |
|---|---|---|---|
| `decomposition` | `none` | `CERTIFIED` (18 cases) | `VALIDATED` is not `OFFICIAL`; no closure/credit/reservation authority |
| `programs` | `none` | `SINGLE_PATH` | P-5 zero-settlement container; no finality gate |
| `method_gate` | `none` | `SINGLE_PATH` | S1-only receipts; `closure_allowed=false` |

No lane currently holds terminal rights. A future change that sets `terminal_rights` to anything
other than `none` must ship with a `CERTIFIED` dual-path lane and matching receipt; otherwise
`tools/dual_path_check.py` refuses with `DP2`. Passing this gate is a necessary condition for
promotion, not an automatic grant: the registrar still decides whether to amend the lane's powers.
In particular, `decomposition` being `CERTIFIED` does not make a proposal `OFFICIAL`.

## D-3 What counts as a judgment checker

A checker is judgment-class when it decides eligibility, validity, partition, membership, or
gate status from structured inputs. The rule applies to checkers that can later underwrite a row
state, an official table, or a closure decision. It applies by the *authority claimed*, not by
the file name: a new tool that acquires such authority enters this registry before it can be a
finality gate.

## D-4 Compute-row exemption

Compute rows whose `pinned_command` produces a deterministic reading are exempt: the pinned
command itself defines the result, and reproducibility checks the reading. Dual-path is not
required for a pure computation. The exemption does not cover a checker that judges a
completion, a proof, a partition, or an eligibility claim; those remain judgment-class.

## D-5 Receipt and gate schema

`receipts/meta/dual-path-<lane>.json` has schema `aml-dual-path-receipt/v1`:

- `lane`, `policy_ref`;
- `primary` and `second`: `{path, sha256}` of the two implementation files at record time;
- `independence`: `same_file=false`, `same_sha256=false`, import sets, shared non-stdlib imports
  (must be empty), source similarity, algorithm labels;
- `cases`: one entry per canned case with `case_id`, `root`, `proposal`, `proposal_sha256`,
  `exit_code_primary`, `exit_code_second`, `primary_stdout_sha256`, `second_stdout_sha256`,
  `agree=true`;
- `all_cases_agree=true`.

`tools/dual_path_check.py --check` re-runs every case live: it validates current file hashes
(`DP4`), runs both implementations (`DP5`), and compares the fresh hashes to the receipt (`DP6`).
A drifted implementation or a stale receipt is refused, not silently accepted.

Commands:

```text
python3 tools/dual_path_check.py --root . --lane decomposition --record
python3 tools/dual_path_check.py --root . --check
python3 tools/dual_path_check.py --root . --selftest
```

## D-6 Decomposition pilot: exact finite-n residue disjointness

The decomposition pilot implements the second path in `tools/decomposition_check_alt.py`. It
deliberately does not import `tools/decomposition_check.py`; it enumerates first values in
`range(n)`, uses finite-set inclusion for residue classes, and outputs the same canonical
`aml-decomposition-decision/v1` view as the primary's `--decision-json` mode.

The pilot also promotes the disjointness predicate from a tested shortcut to a proved predicate.
Let `n >= 2`, `m, m' >= 1`, `0 <= r < m`, `0 <= r' < m'`, and

```text
A(m,r) = { pi in S_n : pi(0) == r (mod m) }
```

Then `A(m,r)` and `A(m',r')` are disjoint iff there is no `v in {0,...,n-1}` with
`v == r (mod m)` and `v == r' (mod m')`. Let `g = gcd(m,m')`. Such a `v` exists iff

1. `(r - r') == 0 (mod g)`, and
2. the least nonnegative solution `v0` of the two congruences satisfies `v0 < n`.

**Proof.** If `v` satisfies both congruences, subtracting gives `g | (r-r')`. The CRT solution
class is `v0 + k*lcm(m,m')`; since `v >= 0`, `v = v0 + k*lcm` with `k >= 0`, so `v0 <= v < n`.
Conversely, if `v0 < n`, set `v = v0`, choose any permutation with `pi(0)=v`, and fill the
remaining `n-1` entries arbitrarily: `(n-1)!` permutations lie in both classes. Finally, if
`v` satisfies both congruences, `pi(0)=v` can be completed to a permutation because
`0 <= v < n`. QED.

Consequences:

- `r mod g != r' mod g` is the **sound** disjoint branch: it implies incompatibility over Z,
  hence no common first value in `[0,n)`. It is not complete when `r ≡ r' mod g` but the least
  CRT solution is `>= n`. Example: `n=4`, `(m,r)=(3,1)` gives first-value set `{1}`;
  `(m',r')=(5,3)` gives `{3}`; `g=1` is compatible, the least CRT solution is `8 >= 4`, and the
  two classes are disjoint over `S_4`. A bare gcd test would report overlap and refuse a valid
  partition.
- `tools/decomposition_check.py` now uses `_crt_least_nonnegative` and tests the exact
  `v0 < n` condition. `tools/decomposition_check_alt.py` enumerates `range(n)` directly. The
  fixture `positive_finite_n_disjoint` locks this case in the 18-case corpus.
- The same finite-domain issue applies to C5 inclusion: over `S_n`, `A(m,r) ⊆ A(m',r')` is not
  equivalent to `m' | m` and `r ≡ r' (mod m')`, because a finite class can be empty or can
  coincide with a parent class without modulus divisibility. The pilot therefore also tests
  `_space_subset` by enumeration over `0..n-1`; `positive_finite_n_subset` locks a case
  (`refine:S00` with shards `(mod 5, r=0)` and `(mod 5, r=2)`) that the old divisibility
  shortcut would wrongly reject.
- The earlier decomposition amendment §5.1 wording "互素时 g=1，两余数类必相交（CRT）" is true
  only for unbounded first values; over `S_n` it is false when the least CRT solution is `>= n`.
  This amendment supersedes that sentence for the finite-domain predicate.

## D-7 Verification status

- `python3 tools/dual_path_check.py --root . --selftest`: 9 cases PASS (including same-file,
  import wiring, output mismatch, stale receipt, missing receipt, and terminal-rights-without-
  certificate poisons).
- `python3 tools/dual_path_check.py --root . --check`: all 3 registry lanes PASS; decomposition
  has 18 agreeing cases and its receipt is fresh.
- `python3 tools/decomposition_check.py --selftest`: 27/27 PASS (includes the finite-n edge).
- `python3 tools/decomposition_check_alt.py --selftest`: 4/4 PASS.
- Not claimed: dual path does not make a checker's output a mathematical proof; it makes
  implementation disagreement detectable and records both readings under one receipt.