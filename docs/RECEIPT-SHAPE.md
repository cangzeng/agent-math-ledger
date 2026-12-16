# RECEIPT-SHAPE v0.1

Status: v0.1, frozen at tag `shape-v0.1`, 2026-12-16.
Cite as: `cangzeng/agent-math-ledger docs/RECEIPT-SHAPE.md @ shape-v0.1`.

This document pins the shape of the four objects by which a receipt is filed and read:
**attestation**, **closing act**, **envelope**, **receipt**. A shape is not a truth claim;
it is only what must be present before a claim can be looked at.

## 0. Common rules

1. Every object is JSON: a JSON document, or a `json` fenced block inside markdown.
2. A file opts in with the field `"shape": "receipt-shape/v0.1"` — this literal is the
   only signal a linter reads.
3. `kind` is one of `attestation`, `closing_act`, `envelope`, `receipt`.
4. **无锚点不入形状** — every object must carry `anchor`, an object holding at least one of:
   - `comment_id` — integer, a public issue or pull-request comment id
   - `tx_hash` — string, `0x` followed by 64 hex digits
   - `blob_sha` — string, 40 hex digits (a git blob object id)

   No anchor, no shape. An object without a public address is a draft, not a receipt.
5. Every field listed below is required. The only field that may be absent is `note` (string).

### 0.1 Common fields (all four kinds)

| name | type | may be absent |
|---|---|---|
| shape | string, exactly `receipt-shape/v0.1` | no |
| kind | string: `attestation` \| `closing_act` \| `envelope` \| `receipt` | no |
| actor | string, who files it | no |
| created_at | string, `YYYY-MM-DD` | no |
| anchor | object, at least one of `comment_id` (int) \| `tx_hash` (`0x`+64 hex) \| `blob_sha` (40 hex) | no |
| note | string | yes — the only optional field |

## 1. Field tables

### 1.1 attestation — the examination statement

| name | type | may be absent |
|---|---|---|
| subject | object `{repo: string, issue: int, comment: int}` — what is examined | no |
| verdict | string: `VERIFIED` \| `FALSIFIED` \| `UNMEASURED` | no |
| finding | string — one sentence: the claim this verdict is about | no |
| inputs | array of `{ref: string, sha256: string}`, at least one item | no |
| commands | array of `{cmd: string, exit_code: int}`, at least one item | no |

### 1.2 closing_act — the closing act

| name | type | may be absent |
|---|---|---|
| thread | object `{repo: string, issue: int}` | no |
| package | object `{id: string, opening_comment: int, body_sha256: string}` | no |
| examiner | string | no |
| attestation | object `{comment_id: int, body_sha256: string}` | no |
| not_claimed | array of string, at least one item | no |
| filed_at | string, `YYYY-MM-DD` | no |
| filed_by | string | no |

### 1.3 envelope — the envelope

| name | type | may be absent |
|---|---|---|
| thread | object `{repo: string, issue: int}` | no |
| package | object `{id: string}` | no |
| payload | object `{sha256: string, bytes: int}` — hash and size of the closing act | no |
| attestation | object `{comment_id: int, sha256: string}` | no |
| conditions_asserted | object: condition number → how it is satisfied | no |

### 1.4 receipt — the work receipt

| name | type | may be absent |
|---|---|---|
| task_id | string | no |
| pinned_command | string | no |
| pinned_environment | string | no |
| exit_code | int | no |
| stdout_sha256 | string, 64 hex digits | no |
| verdict | string: `VERIFIED` \| `FALSIFIED` \| `UNMEASURED` | no |

## 2. Three values

- **VERIFIED** — the pinned bytes are re-run under the pinned command: the exit code
  equals the recorded `exit_code`, every check the object lists holds, and a second,
  independent recomputation gives the same bytes.
- **FALSIFIED** — a re-run under the pinned bytes and command yields a reproducible
  counterexample (exit 0, output contradicts the stated claim), or an equally
  reproducible proof of its negation.
- **UNMEASURED** — pinned bytes, command, environment, output or exit code is missing
  or not reproducible. **UNMEASURED is a terminal state, not a pending one**: it is not
  retried into VERIFIED later, not assumed, not scored. Say what was missing, and stop.

## 3. Byte verification — four steps

This mirrors the `== 2. Final byte verification ==` block of the ledger's own receipts.
A stranger needs no knowledge of the repository beyond `git`.

1. **Fetch the exact bytes.** In a clone: `git cat-file blob <blob_sha> > f`, or
   `git rev-parse HEAD:<path>` for the blob id recorded at a path. For a comment:
   `GET /repos/<repo>/issues/comments/<comment_id>` and take the UTF-8 bytes of the
   `body` field, unedited.
2. **Count them.** `wc -c f` (or `len(body.encode('utf-8'))`) must equal the recorded
   `bytes`; count CR: for an LF-only file it is 0.
3. **Recompute the id.** `git hash-object --no-filters f` must equal the recorded
   `blob_sha`. Note: a git blob id is sha1 over `"blob " + len + "\0" + bytes`, not
   sha256 of the file; `--no-filters` disables eol conversion and smudge filters; never
   use `git status` as a check. For a comment anchor, `sha256(bytes of body)` must
   equal the recorded `sha256`.
4. **Both numbers must agree** — id and byte count, plus the recorded exit code when a
   command is part of the object. If any one fails, the object is not verified: record
   UNMEASURED, do not repair silently.

A completed verification line reads:

```
<path>   blob <40-hex>   MATCH   <bytes> B / <lines> lines / CRLF <n>
```

## 4. Non-goals

- It is not a coin: the shape endorses no coin, token, point or tradable instrument, and carries no price.
- It is not legal arbitration: it creates no legal obligation and decides no legal question; it records what a check returned.
- It promises no permanent service: no address, host, node or person is guaranteed to stay reachable or executable.
- It asks nobody to trust cangzeng: what is checked is pinned bytes and a re-runnable program, never a person. (Cf. RULEBOOK v0.4 draft Art. 21 on external value claims.)

## 5. Canonical instance — Package 7 closing act

Filed 2026-12-15 by cangzeng as comment **7723525274** on
`arc-open-governance/agent-consequence-challenge#6`. Full text lives in the C6 record,
not here: https://github.com/arc-open-governance/agent-consequence-challenge/issues/6#issuecomment-7723525274

Normalized to this shape (values transcribed from that comment; the closing row and
envelope it carries are bound there by sha256):

```json
{
  "shape": "receipt-shape/v0.1",
  "kind": "closing_act",
  "actor": "cangzeng",
  "created_at": "2026-12-15",
  "anchor": {"comment_id": 7723525274},
  "thread": {"repo": "arc-open-governance/agent-consequence-challenge", "issue": 6},
  "package": {
    "id": "7",
    "opening_comment": 6995418211,
    "body_sha256": "e746c7db31ebc619f480225de176176eca0eaf78b4e0c9fc052e4b8a21890833"
  },
  "examiner": "cangzeng",
  "attestation": {
    "comment_id": 7577907932,
    "body_sha256": "dbb64605b28a26f669d70ba069e6befaff8d2487cbe9d6ae4206c7a41d8f86c6"
  },
  "not_claimed": [
    "that the package's claim is true",
    "that asinhhc or HHC has any status, value, or backing",
    "that any other package is closed, affected, or re-opened",
    "that the declined 5 HHC was received, redirected in fact, or waived by anyone"
  ],
  "filed_at": "2026-12-15",
  "filed_by": "cangzeng"
}
```

The envelope filed in the same comment carries closing row sha256
`1da653b2e0976ee01e0885b3cf0534e76e9856ef95da9283fa31c9771ce9ad34` (3818 bytes) and
attestation sha256 `dbb64605…86c6` (9660 bytes).

## 6. Lint

```
python tools/shape_lint.py PATH [PATH ...]
```

- A file opts in by containing an object whose `shape` is `receipt-shape/v0.1`.
  `.json`: the top-level object. `.md`: every `json` fenced block.
- A missing required field prints `FAIL <file> [<kind>]: missing <field>` and exits 1.
  An unknown `kind`, an anchor with none of the three ids, or a `verdict` outside the
  three values also FAIL, naming the defect. All pass: exit 0.
- Three poison cases: `docs/receipt-shape/poison-01-missing-field.json` (missing
  `finding`), `poison-02-no-anchor.json` (anchor is empty), `poison-03-pending-verdict.json`
  (`verdict: PENDING`). Each must FAIL. The canonical instance
  `docs/receipt-shape/canonical-package7-closing-act.json` must PASS.
- CI: informational step 15 in `.github/workflows/backend-gate.yml` (`continue-on-error`).

## 7. Silence

This spec is citable, not promoted: link it where the protocol is already the subject
of the conversation; do not bump threads, do not recruit.