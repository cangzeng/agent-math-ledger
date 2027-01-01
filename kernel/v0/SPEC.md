# CANGZENG Kernel Specification v0

Status: **v0 draft**, 2027-01-01.
Reference verifier: `kernel/v0/verify.py`.
Conformance vectors: `kernel/v0/vectors.json` (6 golden, 22 poison).
Builder: `kernel/v0/build_vectors.py`.

Normative keywords `MUST`, `MUST NOT`, `SHOULD`, `MAY` are used in the RFC 2119 sense.

## 1. Scope and non-goals

The kernel answers only two questions:

1. **What happened?** — append-only evidence: artifacts, identity keys, events, hash links, revocation.
2. **Why was a claim accepted, rejected, or left undecided?** — task definition, submission, run receipt, verdict, dispute/rejudgment.

One sovereign ledger MUST have exactly **one append-only event log**. The two namespaces below share that log, its sequence, its ordering rule, and its hash chain. They are not two physical databases.

`evidence/*` namespace:

- `key_rotated`, `revoked`, `migration_declared`

`verdict/*` namespace:

- `task_defined`, `submission_registered`, `receipt_recorded`, `verdict_issued`

Not in the kernel (MUST NOT be required to validate a kernel log): credit, five boards, capability decay, founder grants, enterprise memory, domain-specific mathematics/physics/falsification semantics, federated governance, courts, pages, work-order generators. Cross-ledger **reference semantics** are in the kernel; cross-ledger governance is not.

## 2. Base objects

There are exactly **three base object types**: `artifact`, `key`, `event`.

### 2.1 `artifact`

```json
{
  "sha256": "<64 lowercase hex>",
  "media_type": "<non-empty media type>",
  "locator": "<optional non-empty locator>"
}
```

- `sha256` is the SHA-256 digest of the exact content bytes.
- `media_type` and `locator` do not change the content identity.
- `locator` is a hint, never an identity or an availability guarantee.

### 2.2 `key`

```json
{
  "key_id": "key:<id>",
  "alg": "ed25519",
  "public_key": "<64 lowercase hex, 32-byte ed25519 public key>",
  "fingerprint": "<64 lowercase hex>"
}
```

`fingerprint = sha256(UTF8("ed25519") || 0x00 || raw_public_key)`.
`key_id` matches `^key:[a-z0-9][a-z0-9._-]{1,63}$`.
`alg` MUST be `ed25519` in v0. Unknown algorithms require a new version.

### 2.3 `event`

An `event` is the only kind of state-changing record. There are seven event subtypes, listed in section 4. Keys and artifacts enter a ledger through events and payload references; they have no separate mutable table.

## 3. Canonical encoding, hashing, and signatures

### 3.1 Canonical JSON

Kernel JSON uses:

- UTF-8, no BOM; files end with LF.
- Object keys sorted by Unicode code point (Python `sort_keys=True`).
- Separators `,` and `:` with no insignificant whitespace.
- Strings escaped per JSON, non-ASCII characters emitted as raw UTF-8 (`ensure_ascii=False`).
- No floating-point numbers; no `NaN`/`Infinity`; duplicate object keys are forbidden.
- Integers, booleans, null, strings, arrays, objects only.

The canonical bytes are the UTF-8 encoding of this serialization.

### 3.2 Event envelope

```json
{
  "schema": "cangzeng.kernel.event/v0",
  "ledger_id": "<ledger id>",
  "seq": 1,
  "prev_hash": "<64 lowercase hex>",
  "namespace": "evidence|verdict",
  "kind": "<event kind>",
  "actor_key_id": "key:<id>",
  "timestamp": "YYYY-MM-DDTHH:MM:SSZ",
  "payload": {},
  "depends_on": [],
  "signature": "<128 lowercase hex>",
  "event_hash": "<64 lowercase hex>"
}
```

- `ledger_id` matches `^[a-z0-9][a-z0-9._-]{2,63}$` and MUST be identical for all events in one log.
- `seq` starts at 1 and MUST increase by exactly 1.
- `prev_hash` for `seq=1` is `64 × "0"`; afterwards it MUST equal the previous record's `event_hash`.
- `namespace` MUST match the kind mapping in section 4.
- `timestamp` is UTC RFC 3339 second precision; sequence numbers, not timestamps, define log order.
- `depends_on` is optional when empty; when present it is a list of cross-ledger references (section 6).
- No unknown top-level fields are allowed in v0.

### 3.3 Hash and signature

Let `U` be the event object without `signature` and `event_hash`.

```text
event_hash = lowercase_hex( sha256( canonical_bytes(U) ) )
event_id   = "evt:" + event_hash
signature  = lowercase_hex( ed25519_sign( signer_key, raw_bytes(event_hash) ) )
```

The signature is over the **32 raw bytes** decoded from the 64-hex `event_hash`. `event_id` is derived, never stored as a separate mutable field.

## 4. Event types

| kind | namespace | required payload fields |
|---|---|---|
| `task_defined` | verdict | `task_id`, `statement`, `inputs`, `predicate`, `evaluator_id`, `evaluator_version`, `resource_bounds` |
| `submission_registered` | verdict | `submission_id`, `task_ref`, `artifacts` |
| `receipt_recorded` | verdict | `receipt_id`, `task_ref`, `submission_ref`, `artifacts`, `exit_code`, `raw_output`, `environment_digest`, `evaluator_id`, `evaluator_version` |
| `verdict_issued` | verdict | `verdict_id`, `task_ref`, `submission_ref`, `receipt_ref`, `result`, `evidence_refs`, `reason_code`; optional `supersedes` |
| `revoked` | evidence | `target_ref`, `reason_code` |
| `key_rotated` | evidence | `new_key`, `previous_key_id`, `reason_code`, `new_key_proof` |
| `migration_declared` | evidence | `from_schema`, `to_schema`; optional `migration_artifact`, `note` |

Shared payload rules:

- `artifact` fields use the object in section 2.1.
- `event_ref` is exactly `{"event_id": "evt:<64 hex>", "event_hash": "<same 64 hex>"}` and refers to an earlier event in the same ledger.
- IDs (`task_id`, `submission_id`, `receipt_id`, `verdict_id`) match `^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$`.
- `environment_digest` matches `^sha256:[0-9a-f]{64}$`.

### 4.1 `task_defined`

- `statement` and `predicate` are artifact refs; `inputs` is a list of artifact refs (may be empty in v0).
- `evaluator_id`, `evaluator_version` are non-empty strings. They bind the evaluator identity and version; the kernel does not execute or interpret the evaluator.
- `resource_bounds` is a non-empty object. Its internal keys are application-level and MUST contain no floating-point numbers.
- `task_id` MUST be unique in the ledger. Task definitions are immutable; a change is a new `task_id`, never a redefinition.

### 4.2 `submission_registered`

- `task_ref` MUST resolve to an earlier, unrevoked `task_defined` event.
- `artifacts` MUST be a non-empty list of artifact refs.
- `submission_id` MUST be unique.

### 4.3 `receipt_recorded`

- `task_ref` and `submission_ref` MUST resolve to earlier, unrevoked events, and the submission's task MUST equal `task_ref`.
- `evaluator_id` and `evaluator_version` MUST equal those bound in the task definition.
- `exit_code` is an integer (booleans are not integers).
- `raw_output` is an artifact ref; the core requires a content-addressed pointer, not inline stdout/stderr.
- `receipt_id` MUST be unique.

### 4.4 `verdict_issued`

- `task_ref`, `submission_ref`, `receipt_ref` MUST resolve to earlier, unrevoked events whose task/submission/receipt chain agrees.
- `result` is `PASS`, `FAIL`, or `UNDECIDED`.
- `PASS` and `FAIL` MUST include at least one artifact ref in `evidence_refs`; `UNDECIDED` may have an empty list.
- `reason_code` is a non-empty string.
- For one submission, the first verdict MUST omit `supersedes`; every later verdict MUST include `supersedes` pointing to the latest previous verdict event on that same submission. Old verdicts stay in the log; the latest unrevoked verdict is the effective one.
- `verdict_id` MUST be unique.

### 4.5 `revoked`

- `target_ref` MUST resolve to an earlier, unrevoked event of kind `task_defined`, `submission_registered`, `receipt_recorded`, or `verdict_issued`.
- v0 MUST NOT revoke `key_rotated`, `revoked`, or `migration_declared` events. Key retirement uses rotation.
- `reason_code` is a non-empty string. A target may be revoked once; revocation is an append-only event and does not delete the target.

### 4.6 `key_rotated`

- `new_key` is a valid key object. `previous_key_id` is `null` only for the genesis event (`seq=1`) and MUST equal the current active key id afterwards.
- `new_key.key_id` MUST NOT already be registered.
- `new_key_proof` is an ed25519 signature by **the new key** over:

```text
canonical_bytes({
  "ledger_id": "<ledger_id>",
  "previous_key_id": <previous_key_id or null>,
  "new_key": <new_key object>
})
```

- The event `signature` itself MUST be made by the old active key. Exception: the genesis event (`seq=1`) has no old key, so its event signature MUST verify with `new_key`; the genesis event MUST be the first event of the log and MUST have `previous_key_id: null`, `actor_key_id == new_key.key_id`.

### 4.7 `migration_declared`

- `from_schema` and `to_schema` match `^cangzeng\.kernel\.event/v[0-9]+$` and MUST differ.
- Optional `migration_artifact` is an artifact ref; optional `note` is a non-empty string.
- v0 records the declaration and NEVER rewrites old events. New-schema events require a new validator version; v0 validation continues to require schema `v0` for all validated records.

## 5. Validation order and state

A conforming validator MUST process records in order and enforce at least:

1. canonical JSON rules, required envelope fields, no unknown top-level fields;
2. `schema == "cangzeng.kernel.event/v0"`, `ledger_id` consistent, `seq` contiguous from 1;
3. `prev_hash` equals previous `event_hash` (zero hash for seq 1);
4. kind/namespace mapping and payload shape;
5. `event_hash` recomputation matches stored `event_hash`;
6. `signature` format and ed25519 verification against the active key (or genesis `new_key`), and `new_key_proof` for rotations;
7. reference resolution, uniqueness, evaluator binding, verdict/supersedes rules, revocation rules;
8. `depends_on` references (section 6).

Error classes used by the reference implementation:

`E_SCHEMA`, `E_CANONICAL`, `E_HASH`, `E_CHAIN`, `E_SEQUENCE`, `E_SIGNATURE`, `E_KEY`, `E_REF`, `E_DUPLICATE`, `E_DEPENDENCY`, `E_VERDICT`, `E_REVOKE`, `E_PAYLOAD`.

State summary (what a conformance run compares):

```json
{
  "ledger_id": "...",
  "events": 5,
  "active_key_id": "key:alpha",
  "task_ids": ["task-001"],
  "submission_ids": ["sub-001"],
  "receipt_ids": ["receipt-001"],
  "verdict_ids": ["verdict-001"],
  "active_verdicts": {"sub-001": {"verdict_id": "verdict-001", "result": "PASS"}},
  "revoked_event_hashes": [],
  "migrations": []
}
```

Effective verdicts exclude a verdict whose latest verdict event, submission, task, or receipt is revoked. Revocation never erases the old event from the log.

## 6. Cross-ledger references

The only core cross-ledger reference shape is:

```json
{"ledger_id": "<ledger id>", "event_id": "evt:<64 hex>", "event_hash": "<64 hex>"}
```

- `event_id` MUST equal `"evt:" + event_hash`.
- `depends_on` MAY contain these references at top level. There is no global time order and no total order across ledgers.
- Cross-ledger causality MUST be expressed by explicit `depends_on` hashes. References such as `"latest"`, wildcards, or "current state" are forbidden (`E_SCHEMA` / `E_REF`).
- If `ledger_id` is the current ledger, the target MUST exist earlier in the same log and match both fields. If it is another ledger, the validator checks shape only; it does not fetch remote state. Federated discovery/governance stays outside the kernel.

## 7. CORE admission rule

Every CORE rule MUST be supported by at least one of:

1. a real failure receipt (an observed failure it prevents);
2. a reproducible poison case (a concrete negative vector that must fail);
3. a threat-model argument stating attacker capability, broken invariant, and attack path.

"Future may be risky" or a governance preference is not sufficient. Conversely, non-rewrite, key rotation, revocation, and canonical encoding may enter CORE on poison/vector + threat argument without waiting for a real incident. Every CORE rule without one of the three supports moves to LAB.

## 8. Versioning and durability

- Spec versions are immutable; new behavior uses a new version and, where needed, `migration_declared` events.
- Hash and signature algorithms are identified by explicit ids (`sha256`, `ed25519`); migration MUST NOT rewrite old hashes/signatures.
- Golden and poison vectors are permanent and SHOULD be replayed by every implementation.
- Core MUST NOT bind to GitHub, a website, a registrar, or a particular model/toolchain.
- A core change MUST preserve an old-version interpreter or provide cross-version replay evidence.

## 9. Conformance v0 and scope of acceptance

`kernel/v0/vectors.json` contains 6 golden and 22 poison cases covering the task→submission→receipt→verdict pipeline, key rotation, cross-ledger `depends_on`, revocation, verdict supersession, migration declaration, and the poison classes above.

A conforming implementation MUST:

- reproduce every golden `summary` exactly;
- reject every poison case with the declared error class;
- pass the RFC 8032 Ed25519 test vector (if implementing its own signer/verifier);
- run offline against the frozen vectors without consulting GitHub or a registrar.

This v0 acceptance is a **portability test, not a proof of ten-year durability**. Durability is supported only by permanent vectors, old interpreters, migration events, and cross-version replay over time.

## 10. Layer map (non-normative)

| Existing/ future object | Layer |
|---|---|
| event log, artifact/key/event, hash links, revocation, `depends_on`, task/submission/receipt/verdict | CORE |
| evaluator programs, predicate content | evaluator artifact (referenced by CORE; not interpreted by CORE) |
| math/physics/falsification registries, cnet symbols, judgment factory | APP |
| enterprise memory, derived explanations, five boards, capability decay, founder grants, leaderboards | VIEW / APP (never consensus core) |
| federation governance, courts, registrar roster | OUTER |
