# Kernel v0 internal cross-implementation validation

Status date: 2027-01-01.

This directory records an **internal two-implementation cross-check** of the
frozen kernel v0 specification and vectors. It is deliberately not labelled an
external clean-room audit, and it is not an external task trial.

## Frozen inputs

- `kernel/v0/SPEC.md` sha256: `cc775ef011c2f9450bde10693aa5bee69c8ab31b0b5e10df69751c1125091f7a`
- `kernel/v0/vectors.json` sha256: `e4629091b483135f6cb2ee28c19c127fde7ef43d3ad3904e70a5a1f9a56c9877`
- 6 golden + 22 poison vectors, unchanged from the PR #313 delivery.

## Two implementations

- `py_impl/validate.py` — Python 3 stdlib only; includes its own pure-Python
  Ed25519 implementation and RFC 8032 vector-1 self-test.
  sha256: `a770a445b9227892577aeb6be036c8c1be994bd4f09d5278ecbebff9eb3b0690`
- `js_impl/validate.mjs` — Node.js built-in `node:crypto` Ed25519; separate code
  base, no shared source with the Python implementation.
  sha256: `6fdd229b2d684d46d11e6faf731648a9dd686ca92a45bf4baf0728b84cec9fca`

Both were written from `SPEC.md` and the frozen vectors without reading
`kernel/v0/verify.py` or `kernel/v0/build_vectors.py`.

## Results

- Ed25519 RFC 8032 self-test: Python PASS, Node PASS.
- Frozen vectors: Python 28/28, Node 28/28, Python-vs-Node 28/28 exact result
  match (golden summaries and poison error classes).
- Deterministic synthetic suite: 48 cases total — 25 valid golden prefixes,
  4 freshly signed valid ledger variants (pass, revocation, verdict
  supersession, key rotation), and 19 targeted mutations (23 cases have an
  explicit expected outcome, 29 are valid, 19 invalid). Python-vs-Node match:
  48/48; no mismatches.
- Internal self-run lifecycle `D01-internal-pass`: fresh `key:delta`, full
  task → submission → receipt → verdict PASS chain; both implementations and
  the reference verifier accept it with identical effective-verdict summary.
  This is an internal rehearsal only, not an external team task closure.

Machine-readable hashes/results: `report.json`.

## Reproduce

```bash
python kernel/v0/cleanroom/py_impl/validate.py --selftest
node kernel/v0/cleanroom/js_impl/validate.mjs --selftest
python kernel/v0/cleanroom/diff_test.py \
  --report kernel/v0/cleanroom/report.json \
  --write-demo kernel/v0/cleanroom/internal-demo-vectors.json
python kernel/v0/verify.py --vectors kernel/v0/cleanroom/internal-demo-vectors.json
```

Current expected output ends with `DIFF_TEST PASS`.

## Honest limitation

Both implementations were produced by the same agent in adjacent context. They
exercise independent code paths and two different Ed25519 stacks (pure Python
vs OpenSSL via Node), which catches implementation-level divergence and spec
ambiguity. They cannot rule out a shared misreading of the specification by the
same author. For an externally credible clean-room claim, hand `SPEC.md` and
`vectors.json` to an outside implementer who has not seen `verify.py` or this
directory; that remains a separate acceptance gate along with an external task
closure.
