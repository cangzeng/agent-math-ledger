# Lean S1 worked example — EXT-OEIS-0050

This directory is a copy-ready S1 bundle for the open card `EXT-OEIS-0050`
(A005408, odd numbers). It is an example under `docs/examples/`, not a merged
submission and earns no credit until someone copies it to `submissions/EXT-OEIS-0050/`,
replaces `<your-github-login>`, opens a PR, and the registrar merges it.

Files:
- `Statement.lean` — declares `target : Prop` and includes `#check target`.
- `origin.json` — carries the card's `statement_sha256` and the `lean_target_sha256`
  computed from the submitted target body.
- `lakefile.lean`, `lean-toolchain`, `lake-manifest.json` — pinned Lake/Mathlib
  scaffold (Lean `v4.34.1`, Mathlib `v4.34.1` / rev `d13f23b7…`).
- `judge.json` — expected S1-only structure verdict (`ARTIFACT_STATED`, not CLOSED).

Verify locally without Lean: `python3 tools/lean_stage_check.py EXT-OEIS-0050 docs/examples/lean-s1-EXT-OEIS-0050 --root .`
(the script exits 1 for S1-only even when `s1.pass` is true; read `state`).
