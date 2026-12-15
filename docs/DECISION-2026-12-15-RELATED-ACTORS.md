# Decision — 2026-12-15 — related actors get a list, and day-45 gets a count

## What was built

| file | what it is |
|---|---|
| `registry/related-actors.json` | the declared list of accounts that are **not** external for counting purposes; today it holds one entry, `ziqingsuper` = `registrar-alternate` |
| `tools/day45_shape.py` | the day-45 shape check as a program: forks and PRs, each printed as `raw / excluded / external`, with `--as-of`, `--selftest` (14 cases), and `UNDECIDED` when an actor cannot be read |
| `data/day45-shape-2026-12-15.json` | today's reading, committed as a snapshot so the number is not a memory |

## Why this is not a threshold change

The pre-register froze the definitions on 2026-11-28, before the first external artifact:

> external fork：由非 registrar 控制的 GitHub 账号创建、且 commit history 中不含 registrar 作者身份的 fork。**registrar 的小号或共享凭据创建的 fork 不计入。**

That clause already excluded alt accounts — it just never said **which** accounts, so every reading of it was a judgement call made after the fact. This decision supplies the names, in a file, dated **28 days before** the day-45 checkpoint (`2027-01-12T00:57:51Z`, `docs/PROBE-T0.md`). The 45/90-day clock, the Σ=4 weighted gate and the L0/registrar exclusion are untouched.

The list is a declaration, not a proof. `registry/related-actors.json` says so in its own `not_claimed` field: it does not assert that `ziqingsuper` is the same person as the registrar; it asserts that the register treats it as such, on stated evidence, from a stated date. What the exclusion rests on is the declaration being **visible and dated**, not on it being unarguable.

## Two false readings this build caught in itself

**1. Every fork inherits the registrar's commits.** The first run classified `zambodotdev/agent-math-ledger` as `excluded · registrar-authored-commits`, because the fork's history naturally contains every upstream commit — all authored by `cangzeng`. Read literally, that clause would exclude *all* forks, i.e. guarantee a day-45 failure. Fixed: authorship is judged on **fork-only commits** (SHAs absent from the parent), and a fork with no fork-only commits is `excluded · mirror only`.

**2. First page is not the history.** Fetching one page of 100 commits per repo made old upstream commits look fork-only, which re-excluded `zambodotdev` for the wrong reason. Fixed: full pagination on both sides (`api_all`). Both bugs are now selftest cases (`inherited upstream commits do not poison a fork`, plus the mirror-only and registrar-authored variants), so a future edit that reintroduces either one fails the selftest instead of quietly changing the count.

## Reading as of 2026-12-15

| repo | forks raw / excl / ext | PRs raw / excl / ext |
|---|---|---|
| `cangzeng/agent-math-ledger` | 2 / 1 / **1** | 3 / 2 / **1** |
| `cangzeng/agent-physics-ledger` | 1 / 1 / 0 | 1 / 1 / 0 |
| `cangzeng/falsification-ledger` | 1 / 1 / 0 | 1 / 1 / 0 |
| **total** | **4 / 3 / 1** | **5 / 4 / 1** |

The single external fork and the single external PR are both `zambodotdev`, both dated 2026-11-28, both about `ROW-2026-0006` — the beacon. **`RESULT: CHANNEL PASS`.**

The exclusion does not decide this verdict: with `ziqingsuper` counted as external the numbers would be 4/0/4 and 5/0/5, still not zero. Removing it is what makes the verdict honest — the remaining external evidence is the one artifact that was never the registrar's own work.

## What this does not do

- It does not delete `ziqingsuper` from the record: its three forks, three PRs and the PHY-0003 material remain in the ledger and in `agent-physics-ledger/registry/related-actors.json`. Only the **external count** subtracts them.
- It does not touch the day-90 demand verdict: that lane already excludes L0 and registrar-authored closures by frozen rule, and nothing here widens or narrows it.
- It is not wired into CI yet: the check needs a token with cross-repo read, and `backend-gate` runs on `GITHUB_TOKEN` scoped to one repo. Run it by hand: `GH_TOKEN=… python tools/day45_shape.py --as-of 2026-12-15`; a red build is worse than a documented manual step.

## How to re-read it

```
python tools/day45_shape.py --selftest                       # 14 cases, no network
GH_TOKEN=… python tools/day45_shape.py --as-of 2027-01-12 \
    --write data/day45-shape-2027-01-12.json                 # the checkpoint itself
```

`UNDECIDED` is a real outcome: if any undeclared account's commits or files cannot be read, the tool refuses to say `PASS` or `FAILED` and names what it could not see.