# Corpus layer: one pass by the author, 2026-12-13

This file records a run of the 24-digest check by the author of the export. It is filed for
completeness, not as a discharge of independence. **The corpus layer's independence
requirement is unchanged by it.** dbottrader's reading — "reused for the export, open for the
corpus" — still stands, because the check below and the check that closed the row were both
made by the same side.

## What was run

Anchor: `cangzeng/semantic-grounding-corpus@ba7b403729e9e58fdf8abce1b4d0acaed6e908bd`,
taken from `corpus/ANCHOR.json`.

1. `python tools/fetch_corpus.py` — **failed in this environment**, not in principle. The
   download is `https://codeload.github.com/cangzeng/semantic-grounding-corpus/zip/<commit>`;
   `urllib` took 8,053,167 of 8,288,758 bytes and raised
   `http.client.IncompleteRead` when the connection was cut. No digest was read from a
   partial file.
2. Re-downloaded the same URL with resume and retries:

   ```
   curl -L --retry 5 --retry-all-errors --retry-delay 3 -C - --max-time 900 \
        -o corpus.zip https://codeload.github.com/cangzeng/semantic-grounding-corpus/zip/ba7b403729e9e58fdf8abce1b4d0acaed6e908bd
   ```

   8,288,758 bytes, 36 zip entries, 25 extracted (`MANIFEST.txt` plus `attachments/`).
3. `sha256(corpus/MANIFEST.txt)` = `d5816c34614882761ec118eeef4ede8db70fe98121bfd501426189eebf9a2a49`
   — equal to `manifest_sha256` in `corpus/ANCHOR.json`, and to the anchor carried by
   ROW-2026-0018. Manifest lines: 24.
4. `python checker/verify_manifest.py`

   ```
   MANIFEST entries: 24
   Files checked: 24
   RESULT: ALL 24 DIGESTS MATCH
   ```

   Exit code 0.

## Two details worth checking against the row

- The checker's final line is exactly the `expected_output` of `protocol_slots[0]`
  (`RESULT: ALL 24 DIGESTS MATCH`), and
  `sha256("RESULT: ALL 24 DIGESTS MATCH")` = `f51a298676b14f80…`, which is the
  `sha256_output` the slot claims. The expected output is therefore not a description of a
  hoped-for result; it is the hash of a string that a run actually produces.
- 24 is the count of manifest entries, not of attachments. Twelve PDFs plus twelve text
  extracts. See `README.md`, "Two counts, two units".

## Status of this layer after this run

Two passes exist: the receipt that closed the row, and this one. A third party running the
same two commands would be the first independent pass; nothing in this file stands in for
that, and no claim elsewhere in this export is upgraded by it.
