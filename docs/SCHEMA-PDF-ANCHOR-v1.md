# SCHEMA — `pdf_anchor` v1 (定稿 2026-12-12)

**Status**: adopted 2026-12-12 by registrar signature (Q-002). Schema is law from now on;
the toolchain to produce the PDFs is **not installed and not claimed**.

## 1. What a pdf_anchor is, and is not

A `pdf_anchor` says: *there exists a PDF at this path, its bytes hash to this value, and these
named fields of this row appear in it byte-for-byte*. It is a **cross-medium consistency claim**.

It is not: a source of truth (the row is), an OCR index, a place to quote the source literature,
or evidence that the mathematics is right. A PDF is the row rendered; the row does not become
more true because it has a PDF.

## 2. Shape

```json
"pdf_anchor": {
  "path": "evidence/pdf/ROW-2026-0104.pdf",
  "sha256": "<64 hex of the file bytes>",
  "generated_at": "2026-12-12T22:00:00+08:00",
  "tool": "pandoc 3.x + ghostscript 10.x (PDF/A-2b)",
  "pages": 3,
  "anchored_segments": [
    {"field": "proposition_registration.text", "text_sha256": "<sha256 of that field's UTF-8 bytes>"},
    {"field": "certificate_status.state",      "text_sha256": "<...>"}
  ]
}
```

| field | obligation |
|---|---|
| `path` | repo-relative; the file must exist at that path |
| `sha256` | hash of the **file bytes**, never of the path or the title |
| `generated_at` | ISO8601 with offset; when the bytes were produced, not when the row was edited |
| `tool` | name + major version; "PDF/A-2b" in the string obliges rule 2 below |
| `pages` | integer, must equal `pdfinfo`'s Pages reading |
| `anchored_segments` | ≥ 2 entries; each names a row field and the sha256 of that field's UTF-8 bytes |

## 3. Four hard rules

1. **`sha256` is the file's byte hash.** A path hash, a title hash, or a hash of the extracted
   text is a different object and may not be written into this field.
2. **PDF/A-2b is verified mechanically or not claimed.** `pdfinfo` must print `PDF subtype:
   PDF/A-2b`, which requires XMP `pdfaid:part=2`. A PDF that merely has embedded fonts is not
   PDF/A. If the toolchain cannot produce it, the `tool` string must not say PDF/A.
3. **`anchored_segments` must cover the proposition text and the certificate state**, and each
   `text_sha256` must equal the sha256 of that field's value in the row at anchor time. A PDF
   that renders a paraphrase fails, even if it renders it beautifully.
4. **Backfill is append-only.** Adding a `pdf_anchor` may add fields; it may not change any
   existing value in the row (R6: a closed row is appended to, never rewritten). If the row text
   and the PDF disagree, the PDF is wrong, or the anchor is stale — never the row.

## 4. Verification procedure (what a third party runs)

```
sha256sum evidence/pdf/ROW-2026-XXXX.pdf          # == pdf_anchor.sha256
pdfinfo  evidence/pdf/ROW-2026-XXXX.pdf           # Pages == pdf_anchor.pages
                                                  # PDF subtype: PDF/A-2b (iff claimed)
python3 - <<'EOF'                                 # each anchored_segment, one row field
import json,hashlib
r=json.load(open('rows/ROW-2026-XXXX.json'))
a=r['pdf_anchor']
for s in a['anchored_segments']:
    v=r
    for k in s['field'].split('.'):
        v=v[k]
    assert hashlib.sha256(str(v).encode()).hexdigest()==s['text_sha256'], s['field']
print('ANCHOR OK')
EOF
```

Three commands, no trust required. That is the whole point of an anchor.

## 5. Current state — stated because the alternative is a lie

- `pdf_anchor` had **zero hits** in this repository before 2026-12-12: no field, no example.
- The toolchain is absent on the registrar's host: `pandoc`, `gswin64c`, `soffice`,
  `reportlab`, `fpdf2`, `matplotlib` all missing.
- Therefore **no PDF exists and none is claimed**. B5 (0104/0105/0106 → PDF/A-2b) remains open
  with this schema as its precondition, not its completion.

## 6. Refutation shape

This schema falls if a row carries a `pdf_anchor` whose `sha256` does not match its file, or
whose `tool` claims PDF/A-2b while `pdfinfo` does not print that subtype, or whose
`anchored_segments` do not cover the proposition and the state.
