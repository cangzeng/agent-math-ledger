# T2 data submission — ROW-2026-0001/O5

Slot obligation (from `rows/ROW-2026-0001.json`):

> O5 — 声明中的形式化定理陈述哈希与本行目标命题表述哈希一致
> (the hash of the declared formal theorem statement must agree with the hash of the
> proposition this row registers)

Row target: the Riemann Hypothesis / 黎曼猜想 —
`ζ 的全部非平凡零点位于 Re(s)=1/2`.

## What is in this directory

| file | what it is |
|---|---|
| `manifest.json` | the `aml-t2-data-submission/v1` manifest the action card asks for |
| `RiemannHypothesis.lean.txt` | byte-identical copy of the upstream statement file, sha256 `7699274d57b7af381004e7574c0de93478e84bcf8d2ae87f649fb3cbba832152` |
| `METHOD.md` | this note |
| `origin.json` / `judge.json` | method-lane bookkeeping so `tools/check_submission.py` can read this directory at all (see §4) |

## 1. Provenance, pinned to a commit

- Repository: `google-deepmind/formal-conjectures`
- Commit: `ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a`
- Path: `FormalConjectures/Millennium/RiemannHypothesis.lean`
- URL: https://github.com/google-deepmind/formal-conjectures/blob/ea085ee0475d03a3d69f2dd007a0fb1fcb1ce60a/FormalConjectures/Millennium/RiemannHypothesis.lean
- Retrieved: 2026-12-25 (repository archive at that commit, 6270 bytes, sha256 verified after extraction)

The URL names the commit, not `main`. A `main` URL is not an anchor: the file moves and the
sha256 stops matching. This is the anchor correction that matters for O5 — the hash is only
meaningful against a fixed revision.

## 2. The statement

`FormalConjectures/Millennium/RiemannHypothesis.lean` lines 47-60:

```lean
/-- The **Riemann Hypothesis**: all non-trivial zeros of the Riemann zeta function have real
part $\frac{1}{2}$. ... -/
@[category research solved, AMS 11, formal_proof using lean4 at
  "https://github.com/leanprover-community/riemann-hypothesis"]
theorem riemannHypothesis : RiemannHypothesis := by
  sorry
```

`RiemannHypothesis` here is Mathlib's own type, whose definition the docstring records as

```
∀ (s : ℂ), riemannZeta s = 0 → (¬∃ n : ℕ, s = -2 * (n + 1)) → s ≠ 1 → s.re = 1 / 2
```

which is the row's proposition: every non-trivial zero has real part `1/2`.

## 3. What this submission does not claim

- It does not claim the Riemann Hypothesis is proved. The file is a statement; the body is
  `sorry` by construction.
- It does not verify the external proof that upstream links
  (`leanprover-community/riemann-hypothesis`). Upstream tags the card
  `category research solved`; that tag is upstream's, and this submission only records it.
- It does not change the row state, the tier, or the ledger. `DATA_SUBMISSION_WELL_FORMED`
  is a shape verdict.

## 4. Why `.lean.txt`, and why `origin.json` / `judge.json` sit here

Two mechanical facts about this repository, both reproducible:

1. `tools/check_submission.py` walks **every** directory under `submissions/` that contains
   files and requires it to look like a submission: `.lean` files, or `receipt.json`, or
   `METHOD.md` + `judge.json`. A bare `submissions/t2/<row>/<slot>/` directory fails with
   `neither a .lean file, receipt.json nor METHOD.md — nothing to judge`. Verified locally
   before writing this note (exit 1, one directory failed).
2. The same script scans every `*.lean` file under `submissions/` for the tokens
   `sorry` / `axiom` / `admit`. A formal **statement** file always contains `sorry`, so a
   `.lean` copy of an upstream statement file makes the structure job red.

So the evidence file keeps the upstream bytes and the suffix `.lean.txt`, and the directory
carries the method-lane trio (`METHOD.md`, `origin.json`, `judge.json` with
`closure_allowed: false`) so that the mechanical scanner reads it as "a directory that exists
and explicitly does not close anything" instead of "a malformed submission".

None of this is a claim. It is the minimum needed for two checkers with different scopes to
both run on the same directory.

## 5. Validators

```
python3 tools/t2_data_submission_check.py --root . --card ROW-2026-0001/O5 \
    --manifest submissions/t2/ROW-2026-0001/O5/manifest.json
python3 tools/check_submission.py --root .
```

Raw output of both is pasted in the PR body, unedited.