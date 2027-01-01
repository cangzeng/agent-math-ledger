# Legacy schema → Kernel v0 migration replay report — `ROW-2026-0006`

**Final conclusion: `REPRODUCED`** for the legacy checker replay and the two
independent Kernel v0 validators (David clean-room Go implementation and the
frozen Python reference verifier), with **one documented specification
ambiguity** and **independent human review still pending**.

**Scope statement.** This is a `legacy schema → Kernel v0` migration replay.
It is **not** a `v0 → v1` cross-version validation, and it does not prove
ten-year durability or any new mathematical truth. The legacy row already
records the Sigma closure; this work re-runs its checker and maps the row into
a five-event Kernel v0 log without modifying the legacy row, its credits,
leaderboards, rulebook, or upstream `main`.

---

## 1. Freeze order, inputs, and contamination statement

### 1.1 Clean-room freeze (work package B)

- Public clean-room repository:
  `https://github.com/david8881818/cangzeng-kernel-v0-cleanroom`
- Strict clean-room freeze tag: **`v0.1.0-cleanroom`** at commit
  `eb29f54dd1f01e88f3504c0f32bd9a3645049294`.
  At that tag only the frozen `SPEC.md` and `vectors.json` plus the Go
  implementation/reports were present; the legacy row, legacy checker, and
  reference verifier had not been read.
- Additive CLI compatibility tag: **`v0.1.1-cleanroom`** at commit
  `0b79ca4f69f4e54b1928b02cd0f15240e18e0b53`. This commit changes only
  `cmd/kernelverify/main.go` (`--log` / `--summary` flags) and
  `reports/SHA256SUMS`; `git diff --stat v0.1.0-cleanroom v0.1.1-cleanroom`
  shows no changes to `internal/kernel/**`. Kernel verification semantics are
  identical to `v0.1.0-cleanroom`; 28/28 frozen vectors and selftest were
  re-run.
- Frozen inputs read before the freeze:

| Input at commit `f2e488a2734bf5cd580d90875160d44af1bf1c24` | Bytes | SHA-256 |
|---|---:|---|
| `kernel/v0/SPEC.md` → `inputs/SPEC.md` | 13846 | `cc775ef011c2f9450bde10693aa5bee69c8ab31b0b5e10df69751c1125091f7a` |
| `kernel/v0/vectors.json` → `inputs/vectors.json` | 142045 | `e4629091b483135f6cb2ee28c19c127fde7ef43d3ad3904e70a5a1f9a56c9877` |

- **Explicitly not read before `v0.1.0-cleanroom`:** `kernel/v0/verify.py`,
  `kernel/v0/build_vectors.py`, `kernel/v0/cleanroom/**`, internal Python/Node
  implementations, internal reports, or any other reference behavior. No
  person/agent was asked to describe the reference implementation. Only the
  two frozen inputs above were consulted (plus Go standard-library docs).
- **First contact after freeze:** `kernel/v0/verify.py` at the frozen commit
  `f2e488a2734bf5cd580d90875160d44af1bf1c24` was downloaded only after
  `v0.1.0-cleanroom` was pushed. Its SHA-256 in this run is
  `d3eb67e459b5e46a2dfabbaf4bd9a86c66505817d7adb50614bc754db623e696`.
  It was used only for work packages C/D; it did not change the clean-room
  `v0.1.0` implementation. The later `v0.1.1` commit is a CLI flag addendum
  made after that contact and is recorded as such.
- Did this report's author view PR #313/#314/#315 or the internal dual
  implementation? **No.** The clean-room history contains only the two commits
  above and the T0 work later added for work package C.

### 1.2 Frozen legacy migration inputs

| Item | Value |
|---|---|
| Source repository / commit | `cangzeng/agent-math-ledger` @ `47649e0cd18c11bf2d870bfc4a99b390f4fb61f7` |
| Source object | `rows/ROW-2026-0006.json` (raw bytes preserved, `source-row.json`) |
| Source row SHA-256 | `d6debce6d488e4ed3b25aa3a18a871a7800e0aff8a827a48c913f51009db8ec5` |
| Legacy checker commit | `de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1` |
| Legacy checker path | `checker/beacon_lucas_lehmer.py` → `artifacts/beacon_lucas_lehmer.py` |
| Legacy checker SHA-256 | `59f73928245433fcb8d623fe30f3b31c160af7ac966cf7216060701c11faf2c9` |
| Evaluator binding | `legacy:checker/beacon_lucas_lehmer.py` @ `de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1` |
| Resource bounds | `{"t_seconds":600,"L":50,"k":1,"environment":"python3 >= 3.8, stdlib only"}` |
| Original actor (preserved only in mapping; not impersonated) | `zambodotdev` (external) |
| Original closure timestamp | `2026-11-28T01:02:15Z` |
| Adapter version | `go-legacy-adapter/v0.1.0` (`cmd/legacy-adapter/main.go` SHA-256 `cd92741906e0d32ba54750037adf35f31c5821b69b21dac8bb49d5e6366d0a1a`) |
| Migration time (real run) | `2027-01-01T09:22:11Z` |
| Migration key (new, David local; private key not in repo) | `key:david8881818-legacy-row-0006-2027-01-01` |
| Migration public key | `b0a4b982451447e48f3f71dbdaece0057be7c8225fb458bfe9ddd9ae10d30ea5` |
| Migration key fingerprint | `20ff80c29dfa21cd787b9771e30c4098f27ba2300b1677e128822af3ef785d1a` |

The adapter never signs as `zambodotdev`, the registrar, or any historical
key. The original actor/time/closure relationship is stored in
`artifacts/submission-material.json` and `mapping.json`; the five migration
events are newly signed with David's migration key at the actual migration
time. No `migration_declared` event is used because this is legacy→v0, not
`cangzeng.kernel.event/vN → vM`.

---

## 2. Artifact and event hashes

### 2.1 Inputs and outputs

| Artifact | SHA-256 |
|---|---|
| `source-row.json` | `d6debce6d488e4ed3b25aa3a18a871a7800e0aff8a827a48c913f51009db8ec5` |
| `artifacts/beacon_lucas_lehmer.py` | `59f73928245433fcb8d623fe30f3b31c160af7ac966cf7216060701c11faf2c9` |
| `artifacts/statement.txt` | `3127ec2723f3e1ccf8c05ec22b409f41bd39d7af439d4095f5f546c6bccd41c3` |
| `artifacts/predicate.json` | `edf103dba3055f6e90606e17a65778641e90a3e89a17dffab5660b5e102330fc` |
| `artifacts/submission-material.json` | `0bcab5e19afb0be3caf183373f42830e4a67147827dd26810069b033932ab682` |
| `artifacts/stdout.txt` (337 bytes; CPython 3.13.16 on Windows, CRLF) | `6093891f73082cd6b6dcbca08cb0ed2bae668a3b35df424a2848ca7536efbf4f` |
| `artifacts/stderr.txt` (0 bytes) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `artifacts/environment.json` | `320cc8d11384d12af8b9581cbc17253ef366a49e70697650834c1ffbcc0b6f74` |
| `environment_digest` (receipt field) | `sha256:320cc8d11384d12af8b9581cbc17253ef366a49e70697650834c1ffbcc0b6f74` |
| `mapping.json` | `ae4b8a6b9a784adcfb1e3d34b5ac68a7ca1eac20f8e5590786011e1f1c93fb97` |
| `events.jsonl` | `a445078ba5dab5ba9138dea3568c8481a420c4d883163f144a9182afdeb017f3` |
| `expected-legacy-summary.json` | `7891be35846cf4c6fdde1565da9e91983d1eaf2e95696ae6b2b04c0dbdd43692` |
| `replay-report.json` | `5847c66ba4c62188aa70d14eef5b1f2822f8bc4a1dc970569b474a0eeb1228bc` |

`environment_digest` is exactly `sha256:` + the SHA-256 of the exact bytes of
`artifacts/environment.json`.

### 2.2 Five-event chain and hashes

| seq | kind | namespace | `event_hash` | semantic content |
|---:|---|---|---|---|
| 1 | `key_rotated` | `evidence` | `1bd75a6735769f4f2850136e961db860975adc50d969fa13d1759aca7de16c3f` | Genesis migration key; `previous_key_id=null`; `new_key_proof` signed by new key |
| 2 | `task_defined` | `verdict` | `23c2f808a466188543430036dc15dea42ca9a380757d7fcfb43366f81177264e` | `task_id=ROW-2026-0006:Sigma-trace`; statement/predicate artifact refs; inputs include exact checker bytes |
| 3 | `submission_registered` | `verdict` | `1a18158adb19801f945afa40e952306ee34d878484f1f9158d7c5d7ade056547` | `submission_id=legacy:ROW-2026-0006:zambodotdev`; references source row and closure material |
| 4 | `receipt_recorded` | `verdict` | `7dda8daf2d2b68053216296f9cd65576361b9cd4408d5f8d130c1821f9791580` | exit code 0; real stdout/stderr/environment artifacts; evaluator bound to task |
| 5 | `verdict_issued` | `verdict` | `4b20574cab3770354dd2d1f782c9db0be0ca44b1e4e89161435bd547ad576c3e` | `PASS`; `reason_code=LEGACY_REPLAY_MATCH`; real evidence refs |

**Final log root hash (last event hash):**
`4b20574cab3770354dd2d1f782c9db0be0ca44b1e4e89161435bd547ad576c3e`.

The requested `task_id` literal in the work package was
`ROW-2026-0006/Sigma-trace`; Kernel v0 ID syntax forbids `/`, so the adapter
uses `ROW-2026-0006:Sigma-trace` and records the discrepancy in
`discrepancies/DISC-001-task-id-slash.md`. This is the only schema-level
deviation.

---

## 3. Commands and raw outputs

All commands below run offline except the initial fixed-commit downloads.

### 3.1 Old checker — real run

The adapter invokes the frozen checker with the local CPython interpreter and
records its exact stdout/stderr bytes. Equivalent standalone command:

```powershell
python kernel/v0/legacy-migration/ROW-2026-0006/artifacts/beacon_lucas_lehmer.py
```

Exit code: `0`.

Raw stdout (`artifacts/stdout.txt`, 337 bytes, exact text shown):

```text
iterations: 59  residue: 0
trace_sha256: 3cf8f9ccf322b125fb8d1de4482db28b09d6e11455ba6de3e3661dffc0c6192e
CLOSURE CONDITION: SATISFIED
Submit: PR adding to ROW-2026-0006 history -> event: Sigma trace closure, actor: external, certificate: {type: Sigma, trace_sha256: 3cf8f9ccf322b125fb8d1de4482db28b09d6e11455ba6de3e3661dffc0c6192e}
```

Raw stderr (`artifacts/stderr.txt`): empty (0 bytes).

Observed vs expected:

| Field | Legacy row expected | Real rerun observed | Match |
|---|---|---|---|
| `residue` | `0` | `0` | yes |
| `iterations` | `59` | `59` | yes |
| `trace_sha256` | `3cf8f9ccf322b125fb8d1de4482db28b09d6e11455ba6de3e3661dffc0c6192e` | `3cf8f9ccf322b125fb8d1de4482db28b09d6e11455ba6de3e3661dffc0c6192e` | yes |

### 3.2 Adapter — real-mode generation

```powershell
go run ./cmd/legacy-adapter `
  --source-row ./kernel/v0/legacy-migration/ROW-2026-0006/source-row.json `
  --source-commit 47649e0cd18c11bf2d870bfc4a99b390f4fb61f7 `
  --checker ./kernel/v0/legacy-migration/ROW-2026-0006/artifacts/beacon_lucas_lehmer.py `
  --out ./kernel/v0/legacy-migration/ROW-2026-0006/events.jsonl `
  --manifest ./kernel/v0/legacy-migration/ROW-2026-0006/mapping.json `
  --key-file <local-private-key-json-not-in-repo>
```

The real migration key file exists only at the author's local machine and is
not committed. The generated `reports/adapter-repro.stdout.txt` records a
byte-identical re-run with the same local key and the explicit frozen migration
time `--migration-time 2027-01-01T09:22:11Z`; all four output files and all six
reproduced artifact files matched the committed real run byte-for-byte.

### 3.3 Deterministic test mode

For `--deterministic-test`, the adapter uses the publicly known `TEST_ONLY`
key `key:test-only-legacy-adapter` derived from
`SHA-256("CANGZENG TEST_ONLY legacy-adapter key; NOT a real identity; deterministic tests only")`
and the fixed timestamp `2027-01-01T00:00:00Z`. It must be run into a scratch
directory (or scratch `--out`/`--manifest` paths), otherwise it would overwrite
the real committed events. Two scratch runs produced identical bytes for all
ten files (events, mapping, replay report, expected summary, and all six
artifacts); see `reports/deterministic-test-evidence.json` (`identical: true`).
Deterministic-test events SHA-256:
`f783a5570ed2b9104f6b3393c5f626d020363ac3d928c2a249e12045e05ddb92`.

### 3.4 David clean-room Go verifier

Run this command from the root of the clean-room repository
(`david8881818/cangzeng-kernel-v0-cleanroom`, tag `v0.1.1-cleanroom`); the
identical committed log is also present at the upstream path
`kernel/v0/legacy-migration/ROW-2026-0006/events.jsonl`.

```powershell
go run ./cmd/kernelverify `
  --log ./legacy/ROW-2026-0006/events.jsonl `
  --summary ./legacy/ROW-2026-0006/reports/go.summary.json
```

Exit code `0`; raw output saved verbatim at `reports/go-verify.out.json`:

```json
{
  "valid": true,
  "summary": {
    "ledger_id": "legacy-row-2026-0006",
    "events": 5,
    "active_key_id": "key:david8881818-legacy-row-0006-2027-01-01",
    "task_ids": [
      "ROW-2026-0006:Sigma-trace"
    ],
    "submission_ids": [
      "legacy:ROW-2026-0006:zambodotdev"
    ],
    "receipt_ids": [
      "receipt:ROW-2026-0006:legacy-replay"
    ],
    "verdict_ids": [
      "verdict:ROW-2026-0006:LEGACY_REPLAY_MATCH"
    ],
    "active_verdicts": {
      "legacy:ROW-2026-0006:zambodotdev": {
        "verdict_id": "verdict:ROW-2026-0006:LEGACY_REPLAY_MATCH",
        "result": "PASS"
      }
    },
    "revoked_event_hashes": [],
    "migrations": []
  }
}
```

Go verifier output SHA-256:
`4ce57736ce563cc62479c566aa79f5fa795d41dfe32b368e833dcc11cbeb0c60`.
Summary file SHA-256:
`7891be35846cf4c6fdde1565da9e91983d1eaf2e95696ae6b2b04c0dbdd43692`.

### 3.5 Frozen Python reference verifier

The reference CLI exposes `--selftest` and `--vectors`, not an arbitrary JSONL
log flag; the thin wrapper `kernel/v0/legacy-migration/ROW-2026-0006/tools/reference_verify_log.py` only loads the
unmodified reference file and calls its `validate_log(records)`.

```powershell
python kernel/v0/legacy-migration/ROW-2026-0006/tools/reference_verify_log.py `
  --verify <path-to-upstream>/kernel/v0/verify.py `
  --log ./kernel/v0/legacy-migration/ROW-2026-0006/events.jsonl
```

Reference verifier file SHA-256:
`d3eb67e459b5e46a2dfabbaf4bd9a86c66505817d7adb50614bc754db623e696`.
Exit code `0`; raw output saved verbatim at
`reports/reference-verify.out.json`:

```json
{
  "summary": {
    "active_key_id": "key:david8881818-legacy-row-0006-2027-01-01",
    "active_verdicts": {
      "legacy:ROW-2026-0006:zambodotdev": {
        "result": "PASS",
        "verdict_id": "verdict:ROW-2026-0006:LEGACY_REPLAY_MATCH"
      }
    },
    "events": 5,
    "ledger_id": "legacy-row-2026-0006",
    "migrations": [],
    "receipt_ids": [
      "receipt:ROW-2026-0006:legacy-replay"
    ],
    "revoked_event_hashes": [],
    "submission_ids": [
      "legacy:ROW-2026-0006:zambodotdev"
    ],
    "task_ids": [
      "ROW-2026-0006:Sigma-trace"
    ],
    "verdict_ids": [
      "verdict:ROW-2026-0006:LEGACY_REPLAY_MATCH"
    ]
  },
  "valid": true
}
```

Reference output SHA-256:
`bf948f11b20aad3d1d2c009b976ea2564109f68344233db47b5fb4a3709f9eed`.

Reference verifier on the 28 frozen vectors: `reports/reference-vectors.out.txt`
(exit 0, 28 PASS lines). Reference selftest:
`reports/reference-selftest.out.txt` (`ED25519_RFC8032_VECTOR_1 PASS`).
Clean-room Go verifier on the 28 frozen vectors:
`reports/go-vectors.out.json` (exit 0, `passed == total == 28`).

---

## 4. Three-way comparison

Machine-readable comparison: `reports/three-way-compare.json` (SHA-256
`ffb6a8c2b61c016c1ecc1db142e9296bd6943d2a109859f94ca96ac5a781287c`).

| Channel | Result | Key output |
|---|---|---|
| Old legacy checker (real rerun) | PASS / match | exit 0; `residue=0`; `iterations=59`; `trace_sha256=3cf8f9cc…c6192e`; stdout/stderr as above |
| David clean-room Go verifier (`v0.1.1-cleanroom`) | PASS | `valid=true`; `events=5`; `active_key_id=key:david8881818-legacy-row-0006-2027-01-01`; active verdict for `legacy:ROW-2026-0006:zambodotdev` is `PASS`; `revoked_event_hashes=[]`; `migrations=[]` |
| Frozen Python reference verifier | PASS | `valid=true`; identical summary object to the Go verifier and to `expected-legacy-summary.json` |

- All three channels agree on validity, active verdict (`PASS`), active key,
  task/submission/receipt/verdict IDs, empty revocation list, and empty
  migrations list.
- Go summary == reference summary == `expected-legacy-summary.json`
  (`summaries_equal: true`; SHA-256
  `7891be35846cf4c6fdde1565da9e91983d1eaf2e95696ae6b2b04c0dbdd43692`).
- Both validators report zero errors; there is no verdict or error-class
  divergence.

---

## 5. Discrepancies

1. **DISC-001 — `task_id` slash (specification ambiguity).** Work package C3
   requested `task_id=ROW-2026-0006/Sigma-trace`, but Kernel v0 ID syntax
   `^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$` forbids `/`. Both the reference
   verifier and the clean-room Go verifier reject the slash form with
   `E_PAYLOAD` (`task_id invalid` / `task_id has invalid format`). The adapter
   uses `ROW-2026-0006:Sigma-trace` and records both forms in `mapping.json`.
   Full minimal reproduction: `discrepancies/DISC-001-task-id-slash.md`.
2. **Tool interface note (not a semantic divergence).** The upstream reference
   `verify.py` CLI has no `--log` option; `kernel/v0/legacy-migration/ROW-2026-0006/tools/reference_verify_log.py` calls
   its `validate_log` unchanged. No reference logic was modified.
3. **CLI addendum note.** `v0.1.1-cleanroom` adds `--log` / `--summary` to the
   Go verifier after the clean-room freeze; no verification logic changed
   (`git diff --stat v0.1.0-cleanroom v0.1.1-cleanroom` touches only
   `cmd/kernelverify/main.go` and `reports/SHA256SUMS`).

No other discrepancies were observed. No expected value was edited to force
agreement.

---

## 6. Independent reviewer and Definition-of-Done status

- **Independent reviewer:** **NOT YET COMPLETED.** The three executions in
  Section 4 were performed in this run by David (the migration author). The
  registrar `cangzeng` or another non-David contributor must re-run the
  commands in Section 3 independently and record their result. Until then the
  required "independent reviewer" signature is pending; this report does not
  claim it was completed.
- Work package A (#311 key registration): merged by registrar in
  `cangzeng/agent-math-ledger` PR #311, merge commit
  `f59a3d2635cd3241c1be12a4927debe25e958426`.
- Work package B: `v0.1.0-cleanroom` freeze, public repository, 28/28 public
  vectors, selftest, contamination statement. Hidden 48 synthetic cases and D01
  vector from B5 were **not provided** in this run, so that optional/hidden
  gate is not claimed.
- Work package C: adapter, five-event log, mapping, deterministic-test mode,
  real local key run, and all artifacts are present.
- Work package D: three-way technical replay complete and matching; independent
  human review outstanding.

**Final conclusion:** `REPRODUCED` (technical replay; independent reviewer
pending). Not `REFUTED`; not claiming `INCONCLUSIVE` for the execution itself,
but the external-review requirement remains open.

---

## 7. Uncovered items and limits

- This is legacy schema→Kernel v0 migration replay, **not** v0→v1
  cross-version validation and **not** a ten-year durability proof.
- Only `ROW-2026-0006` is covered. `ROW-2026-0222` / `#45→#55` (rejection,
  re-submission, `supersedes`) is not covered.
- The B5 hidden 48 synthetic cases and D01 lifecycle vector were not provided
  and were not run.
- Independent reviewer has not signed yet (Section 6).
- The real migration private key is local and not in the repository; a third
  party can verify the signed log and can re-run the old checker and both
  validators, but cannot re-sign a new real-key run without that key. The
  deterministic `TEST_ONLY` mode allows complete regeneration of a byte-exact
  test log.
- The legacy checker was run with CPython 3.13.16 on Windows 11
  (`environment.json`); its stdout bytes contain CRLF. Because stdout bytes
  are bound into the events, the exact stdout hash and event hashes are tied
  to this recorded environment. A Linux rerun would need the matching
  environment or an explicit normalization policy; no normalization was
  applied here.
- No upstream `main`, legacy row, credits, leaderboards, rulebook, or
  five-board fees were modified by this migration.
