# AER-1 bridge — what is in this directory

`ROW-2026-0018.json` is **an export, not a ledger row**. It restates one closed row's
receipt so that a machine which knows only the AER-1 digest rule can recompute the set
digest without running any code from this repository.

(The commit that added it, `ffcecb1`, is titled "Add ROW-2026-0018 ledger row JSON file".
That title is wrong — GitHub filled in a filename-derived default and it was accepted.
The file is the export described here; the ledger row itself stays in `rows/`.)

## What is claimed

- Adopted verbatim from AER-1 (`zambo.dev/aer1/corpus.json`, kit 1.6.2): the digest rule,
  per-file `sha256` over exact bytes, one set digest over files sorted by ASCII path.
- **Not** claimed: `vector_count`, `check_count`. AER-1 vectors are input/expected pairs run
  by a runner; this export carries one receipt. Relabelling a receipt as a vector would be
  a false claim, so `aer1_bridge.status` is `partial` and the two counts are declared absent.

## Two digests, both computed here

| rule | value | scope |
|---|---|---|
| native — SHA-256 over the receipt's exact stdout bytes | `349cd2f5c35fd7ee02911eee101ebe97aa078426240e4aa9188c05cc23e9f850` | one receipt |
| AER-1 set — path + NUL + file sha256 + LF, ASCII-sorted | `sha256:9f74949115746af9e7f93598de5fec589e6e7b81c1f0f6128a5083083f515777` | the 5 files listed in the export |

The native value equals the row's `certificate_status.certificates[0].artifact_sha256`,
i.e. the export did not re-derive it from a summary — it re-hashed the bytes.

## How to check without running our exporter

```
python3 tools/aer1_verify_min.py docs/aer1/ROW-2026-0018.json .
```

`tools/aer1_verify_min.py` is a separate 30-line file that does not import
`tools/aer1_export.py`; it re-hashes the listed files and rebuilds the set digest. Expected
output ends with `RESULT: MATCH`.

The exporter can also check its own output:

```
python3 tools/aer1_export.py --check docs/aer1/ROW-2026-0018.json
```

## Disclosed inconsistency

`consistency` in the export:

```
claim_says    : 12
receipt_says  : 24
digests_matched: 24
status        : mismatch: registered prose is stale relative to the receipt
```

The registered proposition text says "all 12 corpus attachments"; the receipt that closed
the row says 24 entries, 24 digests matched. Both are in the export; neither was silently
preferred. Correcting the registered prose is a separate row event and has not been done.
