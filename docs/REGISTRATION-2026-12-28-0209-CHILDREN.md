# REGISTRATION 2026-12-28 — ROW-2026-0209 split children C1 and C2

- Parent slot: `ROW-2026-0209/T1-search`; pin `pin-0209-t1-search-2026-12-25`.
- Selected split: `split-0209-t1-search-pilot` (per `docs/DECISION-2026-12-28-0209-SPLIT-RATIFICATION.md`).
- Scope: register `C1-enumerate-2x2-box2` as a T0 runnable calibration card and `C2-counterexample-certificate-verifier` as a T2 research-definition card. `C3-small-r-decision` remains unregistered (T3).

## C1 — T0 runnable

- card id: `ROW-2026-0209/C1-enumerate-2x2-box2`
- slot fields: `class=enumerate`, `status=open`, `claim_ceiling=NO_CLAIM`, `material_debt=false`
- pinned command: `python3 checker/pruefer_matrix_enum.py --r 2 --bound 2`
- expected output: `PRUEFER_ENUM r=2 bound=2 count=92 list_sha256=493e4bf5e5bce42eb98cfc2fabcdc704c86a9bf53a07f8d6aca580c763f0faaf`
- clean-clone run-proof: `data/run-proof.json` entry `ROW-2026-0209/C1-enumerate-2x2-box2`; exit 0, last line matches the expected output verbatim; `output_sha256=9280f7229766f1399a9fcadc81d2a93a8b3098ba320fa6f77f5dec5d4fcc3df3`; script `checker/pruefer_matrix_enum.py` sha256 `0f22f7a934ca06c2f774d0ee097fdca8dcb2261b6db5de43d325b46bedfe4fb0`.
- receipt tier: `T0` in `data/admissibility-audit.json`; `tasks.json` state `ADMISSIBLE`.
- public dispatch issue: [#199](https://github.com/cangzeng/agent-math-ledger/issues/199) (`help wanted`, `good first issue`).

`NO_CLAIM` is deliberate: the enumeration calibrates the bounded 2x2 box only and does not close the parent Pruefer-summand obligation or any general `r` claim.

## C2 — T2 research-definition

- card id: `ROW-2026-0209/C2-counterexample-certificate-verifier`
- slot fields: `class=Pi`, `status=open`, `claim_ceiling=NO_CLAIM`, `material_debt=true`
- missing:
  - `counterexample cert_schema and obstruction format are not yet pinned`
  - `no verifier for lim1 T_M non-isomorphism is implemented`
  - `must distinguish a finite obstruction from a finite-truncation agreement`
- T2 action: `T2-ACT-ROW-2026-0209-C2-counterexample-certificate-verifier` (lane `research_definition`, open; weight 18.0 per the T2 credit schedule).
- deliverable: one `aml-formalization-proposal/v1` research-contract draft under `proposals/formalization-ROW-2026-0209-C2-counterexample-certificate-verifier-<slug>.json`; shape validator `tools/formalization_check.py`; `DRAFT_VALID` is not acceptance, pin, or tier change.
- receipt tier: `T2` in `data/admissibility-audit.json`; `tasks.json` state `MATERIAL_DEBT`.
- public dispatch issue: [#200](https://github.com/cangzeng/agent-math-ledger/issues/200) (`help wanted`).

## Parent and siblings

- `ROW-2026-0209/T1-search` remains `open` with its existing material debt (`MATERIAL_DEBT` in `tasks.json`); no parent closure is claimed.
- `C3-small-r-decision` remains an unregistered T3 candidate in `proposals/split-ROW-2026-0209-T1-search.json`.

## Derived surfaces regenerated

- `data/admissibility-audit.json` (baseline 363 cards plus C1/C2 = 365; T0 12, T2 28)
- `data/claim-ceilings.json` (C1/C2 entries; counts updated)
- `tasks.json` (447 cards; C1 `ADMISSIBLE`, C2 `MATERIAL_DEBT`)
- `data/t2-actions.json` / `T2-ACTIONS.md` (28 actions: 6 open, 21 fulfilled, 1 withdrawn)
- `data/work-orders.json` / `WORK-ORDERS.md` (394 orders: 41 R-runnable)
- `data/work-order-starters.json` / `WORK-ORDER-STARTERS.md` (399 entries: 392 work orders + 6 open T2 + 1 supplementary)
- `data/formalization-seats.json` (seat `SEAT-ROW-2026-0209-C2-counterexample-certificate-verifier`, status `OPEN`; 19 seats for 19 definition cards) and `data/exam-seat-sla-snapshot.json` (`as_of=2026-12-28`)
- `feed/` (math cards 443; feed check and audit check zero violations)