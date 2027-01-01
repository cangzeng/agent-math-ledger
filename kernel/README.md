# CANGZENG Kernel v0 (draft)

Minimal, domain-neutral kernel extracted from the CANGZENG ledgers and related
derived layers. It is deliberately small: **one append-only event log**, **three
base object types** (`artifact`, `key`, `event`), **seven event subtypes**, and
an explicit cross-ledger reference shape.

- Specification: `kernel/v0/SPEC.md`
- Reference verifier: `kernel/v0/verify.py` (stdlib only, pure-Python Ed25519)
- Frozen vectors: `kernel/v0/vectors.json` (6 golden + 22 poison)
- Deterministic builder: `kernel/v0/build_vectors.py`

## Run

```bash
python kernel/v0/verify.py --selftest
python kernel/v0/verify.py --vectors kernel/v0/vectors.json
python kernel/v0/build_vectors.py   # regenerates vectors.json deterministically
```

Expected: `ED25519_RFC8032_VECTOR_1 PASS`, then all 28 vectors `PASS`.

## v0 boundaries

In CORE: event log, artifacts, keys, hash links, revocation, key rotation,
migration declarations, task/submission/receipt/verdict events, and cross-ledger
reference semantics (`ledger_id + event_id + event_hash`, explicit `depends_on`).

Not in CORE: credit, five boards, capability decay, founder grants, enterprise
memory, domain mathematics/physics/falsification semantics, federated governance,
registrar roster, pages/clients.

This delivery is the specification + golden/poison vector + reference verifier
stage. Dual clean-room implementations and an external-team task trial remain
the next acceptance gates described in the spec.
