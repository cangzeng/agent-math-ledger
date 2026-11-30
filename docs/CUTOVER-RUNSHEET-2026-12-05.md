# Cutover run sheet — v0.3, 2026-12-05 → 2026-12-12

Status: **expanded 2026-11-29 from `CUTOVER-2026-12-05.md`. Nothing here has been executed.**
Not a policy document: it is the same four steps, split into commands with expected output, plus
three findings that must be closed before the tag is cut.

**Checkbox discipline.** A box is checked only when the `expect:` line was observed verbatim in
that session's output. A step that was reasoned about but not run stays unchecked — an unchecked
step is a known gap; a wrongly checked one is a fabricated green.

**Time discipline.** Nothing in S1–S8 may run before 2026-12-05T00:00:00Z. S0 is a data repair and
is legal now, but it must land before the freeze, not after.

---

## Pre-flight findings (measured 2026-11-29, not inherited from any earlier summary)

### F-1 — BLOCKING. Eight rows cannot be read by any frozen instrument.

`ROW-2026-0023..0030` open their history with `"event": "registered by registrar"`. The frozen
v0.1 and v0.2 instruments require the first event to be one of
`("registered", "beacon_registered", "registrar_own_claim_demoted")` by exact equality.

Measured:

| instrument | rows | result |
|---|---|---|
| `v0.1-rulebook@de9e9e9e…` (checker from the tag tree) | current 32 | **exit 1**, `CHECK REJECT: ROW-2026-0023: first history event must be a registration event` |
| same instrument, on a copy with the 8 events normalized to `registered` | current 32 | **exit 0**, 32/32 PASS, `EXTERNAL DEMAND TOTAL : 0.0` |

Consequence if not fixed: the day-90 dual reading ("v0.1 reads 0.0, v0.3 reads 4.0") is not
mechanically available. The v0.1 instrument does not print 0.0 — it prints nothing and exits 1.
That failure would surface on 2027-02-26, at the verdict, 89 days after the cause.

Why nobody saw it: the v0.3 checker uses `str.startswith(REG_EVENTS)`, which accepts both
vocabularies. The lenient gate is correct for forward compatibility and is exactly why the
divergence stayed invisible. The fix is in the data, never in a frozen instrument.

### F-2 — BLOCKING. The agent's pinned instrument would silently downgrade after the retag.

`registrar-agent/registrar_agent.py` (`run_pinned_checker`) clones at `pinned_rulebook_tag` and
then executes a **hardcoded** `checker/check_register.py`. At the v0.3 tag that path still exists
(it is the v0.2 checker), so after flipping `pinned_rulebook_tag` to `v0.3-rulebook` the agent
would keep running the v0.2 instrument while reporting the v0.3 tag. Art. 12–14, the self-dealing
floor and the `SELF-DEALTING` line are all absent from that instrument, so its verdict would be
green from an instrument that does not implement the rules it is being trusted to check.

Fix is in S4 — **before** S5 flips the tag.

> **Closed early, 2026-11-29.** S0 and S4 were executed on 2026-11-29 rather than on the cutover
> day, deliberately: both touch live things (the row set, the deployed agent), and a defect
> introduced on the tag day has no observation window. Evidence is recorded inline. Everything
> from S1 onward still belongs to 2026-12-05.

### F-3 — DISCLOSURE. The rulebook gate binds nothing to the tag.

`rulebook_gate()` requires `TAG@40-hex` format and a `FROZEN` marker in the first line, then
prints `local_sha256`. It never compares that hash with the tag it was given, and it never asks
GitHub whether the tag exists. So a wrong-but-well-formed sha passes. This is a declared limitation
of the gate, not a bug to patch before the cutover; the binding is done by hand in S3 and recorded.

### H-1 — CLOSED 2026-11-30. A closed row was still advertising an open slot.

`ROW-2026-0006` has been `VERIFIED` since 2026-11-28T01:02:15Z (external actor
`zambodotdev`, Sigma trace, residue 0), but `protocol_slots[0].status` still read `"open"`.
The README tells visitors to scan for `status == "open"`, so the scanner re-offered a cell that
had already been closed. This is display hygiene, not evidence: demand is read from certificates,
never from slots. Fixed in S0.6 as a single-row commit, before the freeze.

---

## S0 — Normalize the row vocabulary (before the freeze) — **DONE 2026-11-29**

- [x] **S0.1** Rewrite the first history event of the 8 rows: `"registered by registrar"` → `"registered"`.
      The `actor` field already says `registrar`; no information is lost, so this is a vocabulary
      normalization, not a semantic edit.
      ```
      python - <<'PY'
      import json, glob
      n = 0
      for p in glob.glob('rows/ROW-2026-00*.json'):
          d = json.load(open(p, encoding='utf-8'))
          if d['history'][0].get('event') == 'registered by registrar':
              d['history'][0]['event'] = 'registered'; n += 1
              json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
      print('normalized', n)
      PY
      ```
      `expect:` `normalized 8` — **observed:** `normalized 8`.

- [x] **S0.2** Confirm no other row moved.
      ```
      python - <<'PY'
      import json, glob
      std = {"registered","beacon_registered","registrar_own_claim_demoted"}
      bad = [p for p in glob.glob('rows/ROW-*.json')
             if json.load(open(p,encoding='utf-8'))['history'][0].get('event') not in std]
      print('nonstandard', len(bad))
      PY
      ```
      `expect:` `nonstandard 0` — **observed:** `nonstandard 0`.

- [x] **S0.3** The snippet is idempotent — re-running it must report `normalized 0`, not rewrite
      the rows again. **Observed:** `normalized 0` on the second pass.
      (The v0.3 scoreboard cannot be read yet in this order: the rulebook gate rejects an unfrozen
      file, so the demand reading is deferred to S1.4, one step later. Do not "borrow" a temporary
      FROZEN marker to see the number early — that is a fabricated pass on the one gate being tested.)

- [x] **S0.4** v0.1 instrument now parses the current register.
      ```
      git clone -q --depth 1 --branch v0.1-rulebook https://github.com/cangzeng/agent-math-ledger.git /tmp/v01
      python /tmp/v01/checker/check_register.py rows \
        --rulebook-tag v0.1-rulebook@de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1
      ```
      `expect:` exit 0, `32` PASS lines, `EXTERNAL DEMAND TOTAL :   0.0`.
      **Observed 2026-11-29 (fresh clone of the tag, not a local copy):** exit 0, `32` PASS,
      `EXTERNAL DEMAND TOTAL :   0.0`.
      Cross-check with the v0.3 instrument on the same rows — `4.0`, `SELF-DEALTING 0.0`, exit 0.
      This is the number the day-90 verdict will print for lane 1 — it is now reproducible, and
      that is the whole point of S0.

- [x] **S0.5** Push `rows/ROW-2026-0023..0030.json` with commit message
      `normalize registration event vocabulary so frozen instruments can parse rows 0023-0030`.
      **Observed:** pushed in `543e4e18bf922861b4b248e5b5b6e369f7caeb0a` (batched with the
      amendment and the run sheet; message covers all three). Remote re-read of
      `rows/ROW-2026-0023.json` at that commit: `history[0].event == "registered"`, actor `registrar`.

## S0.6 — Stop re-advertising the closed beacon slot (T-5 hygiene) — **DONE 2026-11-30**

- [x] **S0.6.1** Flip `rows/ROW-2026-0006.json` `protocol_slots[0].status`: `"open"` → `"closed"`.
      No certificate field, state, trace sha, task text or budget was touched. A history entry
      `slot_status_sync` (actor `registrar`, timestamp `2026-11-30T01:39:27Z`) records the reason.
      The entry is deliberately **not** a closure event: `closure_actor` is still `zambodotdev`,
      so the 4.0 stays in the demand lane instead of silently moving to registrar.
      ```
      python -c "import json;d=json.load(open('rows/ROW-2026-0006.json',encoding='utf-8'));print(d['protocol_slots'][0]['status'],d['certificate_status']['state'],d['history'][-1]['event'])"
      ```
      `expect:` `closed VERIFIED slot_status_sync` — **observed:** `closed VERIFIED slot_status_sync`.

- [x] **S0.6.2** v0.1 frozen instrument still parses the full register after the edit.
      ```
      python /d/AGI/v01_check_register.py rows --rulebook-tag v0.1-rulebook@de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1
      ```
      `expect:` exit 0, `53` PASS lines, `EXTERNAL DEMAND TOTAL :   0.0`.
      **Observed:** exit 0, 53 PASS, `0.0`, `REGISTRAR-AUTHORED 4.0` (the 4.0 did not move lanes).

- [x] **S0.6.3** v0.3 merged instrument (probe FROZEN copy, since the real rulebook is not yet
      frozen) reads the same rows as `EXTERNAL DEMAND TOTAL : 4.0`, `SELF-DEALTING : 0.0`,
      `CHECKER v0.3-MERGED DONE.`, exit 0. **Observed:** all four lines verbatim.

- [x] **S0.6.4** Anti-gaming poison suite re-run against the live rows: **12/12 PASS**, including
      `P1 live rows still pass :: rows=53 on_disk=53 demand=4.0`.

- [x] **S0.6.5** Push `rows/ROW-2026-0006.json` alone, with commit message
      `close the already-satisfied Sigma slot on ROW-2026-0006 (display hygiene, no certificate edit)`.
      **Observed:** row-only commit `02ee0f4689efcf4d65b62a26a85a1856315ea359`; remote bytes
      re-read and compared equal to local. Evidence docs followed in two separate commits:
      `5854c84fa8145e7f69b4cfc1af0b08827ee925e5` (FIXLOG) and
      `d409978548c34d9024cd5211b99c2be23c8b1b27` (this run sheet).

## S1 — Freeze the rulebook

- [ ] **S1.1** First line becomes `# RULEBOOK v0.3 — FROZEN (2026-12-05)`. Keep the existing
      parenthetical about the v0.2 accounting clauses and the Art. 5 delay if it still reads
      correctly after the marker; the gate needs `FROZEN` in line 1 and rejects `DRAFT`.
- [ ] **S1.2** Record the post-freeze fingerprint:
      ```
      python -c "import hashlib;print(hashlib.sha256(open('docs/RULEBOOK-v0.3.md','rb').read()).hexdigest())"
      ```
      `expect:` a 64-hex value; write it here: `________________`
      (pre-freeze value on 2026-11-29 was `e5d03115f66b4e3327087a1f1fa152f720ef999ea3aaa020128b1f56ca020c0b`,
      7459 bytes — a different number after S1.1 is correct, an identical one means the edit did not land.)
- [ ] **S1.3** Commit the freeze. Record commit sha: `________________` ← **this is the tag target**.
- [ ] **S1.4** Gate self-test — the real gate accepts the frozen file:
      ```
      python checker/check_register_v03.py rows --rulebook-tag v0.3-rulebook@<sha-from-S1.3>
      ```
      `expect:` `RULEBOOK GATE: PASS frozen_at=v0.3-rulebook@… local_sha256=…`, then
      `EXTERNAL DEMAND TOTAL :   4.0`, `SELF-DEALTING         :   0.0`, exit 0.
      Read this as a **pre-tag** reading: the tag does not exist yet, and the gate only checks the
      format of the spec (F-3), so passing here proves the file is frozen, not that it is pinned.
      The pinned reading is S2.6, after the ref exists.
- [ ] **S1.5** Negative control (must fail) — restore the file immediately after:
      ```
      cp docs/RULEBOOK-v0.3.md rb.negctl
      sed -i '1s/FROZEN/DRAFT/' docs/RULEBOOK-v0.3.md
      python checker/check_register_v03.py rows --rulebook-tag v0.3-rulebook@<sha-from-S1.3>
      mv rb.negctl docs/RULEBOOK-v0.3.md
      ```
      `expect:` `CHECK REJECT: RULEBOOK GATE: rulebook still DRAFT`, exit 1.
      Then re-hash and confirm the sha is back to the S1.2 value — a negative control that is not
      undone cleanly is worse than none.

## S2 — Cut the tags

`git push` is blocked in this environment; tags are cut through the Git Data API (temporary
`public_repo` token, revoked and 401-verified in the same session).

- [ ] **S2.1** Annotated tag object for the rulebook:
      `POST /repos/cangzeng/agent-math-ledger/git/tags`
      `{"tag":"v0.3-rulebook","message":"v0.3 rulebook, frozen 2026-12-05; effective 2026-12-12","object":"<S1.3 sha>","type":"commit"}`
      `expect:` 201, returns the tag-object sha. Record: `________________`
- [ ] **S2.2** Ref: `POST /git/refs` `{"ref":"refs/tags/v0.3-rulebook","sha":"<S2.1 tag-object sha>"}`
      `expect:` 201.
- [ ] **S2.3** Same two calls for `v0.3-checker` on the same commit. This tag is documentary —
      nothing pins it — but it makes the checker's identity addressable.
- [ ] **S2.4** Verify from a clean angle, not from the API that created it:
      ```
      git ls-remote --tags https://github.com/cangzeng/agent-math-ledger.git
      ```
      `expect:` six lines. `v0.1-rulebook`, `v0.2-rulebook` single-line (lightweight);
      `v0.3-rulebook` and `v0.3-checker` appear twice — tag object, then `^{}` peeled commit.
      Confirm the peeled commits both equal the S1.3 sha.
- [ ] **S2.5** Pin choice, recorded deliberately: **pin the peeled commit sha**, so all three
      instruments are pinned to the same kind of object (v0.1/v0.2 are lightweight tags whose pins
      are already commit shas). The annotated tag object sha is recorded in S2.1 but never passed
      to a checker.
      `v0.3-rulebook@<peeled commit>` = `________________`
- [ ] **S2.6** Pinned reading, now that the ref exists: clone at the tag (do not reuse a working
      tree) and run the checker from inside that clone, the way the agent does.
      ```
      git clone -q --depth 1 --branch v0.3-rulebook https://github.com/cangzeng/agent-math-ledger.git /tmp/v03
      cd /tmp/v03 && python checker/check_register_v03.py rows --rulebook-tag v0.3-rulebook@<S2.5 pin>
      ```
      `expect:` `RULEBOOK GATE: PASS`, `EXTERNAL DEMAND TOTAL :   4.0`, exit 0 — and the row count
      equals the repository at that commit (32 before S7.2, 33 after).
      If the clone contains `checker/check_register_v03.py` but the gate output is missing, the tag
      is pointing at a commit older than the merged checker: delete the ref and re-cut from S1.3.

## S3 — Bind the frozen file to the tag (closes F-3 by hand)

- [ ] **S3.1** Fetch the rulebook as stored at the tag and hash those bytes, not the local ones:
      ```
      curl -s "https://api.github.com/repos/cangzeng/agent-math-ledger/contents/docs/RULEBOOK-v0.3.md?ref=v0.3-rulebook" \
        | python -c "import sys,json,base64,hashlib;d=json.load(sys.stdin);print(hashlib.sha256(base64.b64decode(d['content'])).hexdigest())"
      ```
      `expect:` identical to the S1.2 value. If it differs, the tag points at a commit that does
      not contain the freeze — stop, do not proceed to S5.
- [ ] **S3.2** Append to `docs/CUTOVER-2026-12-05.md`: the pinned commit sha, the rulebook sha256,
      and the two tag-object shas. Replace every `<40-hex-sha>` / `<tag>` placeholder in that file.
- [ ] **S3.3** `grep -n "<40-hex-sha>\|<tag>" docs/*.md` → `expect:` no hits.

## S4 — Bind the instrument to the tag (closes F-2) — **DONE 2026-11-29**

Design note, because it changed during execution: the first plan was "add `checker_entry` to
config", which still leaves two edits to remember on the tag day (flip the tag, then flip the
entry). The executed version removes the second edit instead of documenting it: a tag→instrument
map lives in the agent, so flipping `pinned_rulebook_tag` flips the instrument atomically and
forgetting one of two edits is no longer a possible failure. `checker_entry` survives only as an
optional override.

- [x] **S4.1** `CHECKER_ENTRY_BY_TAG` + `checker_entry_for(tag)` in `registrar_agent.py`:
      `v0.1-rulebook`/`v0.2-rulebook` → `checker/check_register.py`,
      `v0.3-rulebook` → `checker/check_register_v03.py`, unknown tag → `""`.
- [x] **S4.2** Three fail-closed behaviours in `run_pinned_checker()`:
      unknown tag → `unknown_rulebook_tag` **before any network call**; entry missing from the
      pinned tree → `no_checker_entry` (no fallback to the old checker); and a 0-exit verdict from
      `*_v03.py` without the completion marker → `instrument_identity_mismatch`.
- [x] **S4.3** Reinstalled, byte-identical:
      `31ce24adf75ca4fc39cd70d8197d2948a8085154f1d03b48cec1ff066683b0ee` on both copies.
- [x] **S4.4** Observe cycle from the deploy root. **Observed:** exit 0,
      `POLL_CYCLE day=1.172 mode=observe`, no `ESCALATE`, no `clone_failed`, no
      `no_checker_entry`. (`grep -c escalate` over the whole log: `0`.)
- [x] **S4.5** Poison suite `instrument-binding-20261129T1300Z/test_h13_instrument_binding.py`:
      **17/17 PASS**, including the poison case "v0.3 entry exits 0 without the v0.3 marker →
      rejected", and the live case "v0.2 pin still parses all 32 rows after S0".
- [ ] **S4.6** Still unexercised until the tag exists: the live identity path (`v0.3-rulebook` →
      clone → run → marker present). On 12-05, after S2.6, run one observe cycle and confirm the
      cycle log contains no `clone_failed` and no `instrument_identity_mismatch`.

## S5 — Flip the config (only after S3.1 passed)

- [ ] **S5.1** `pinned_rulebook_tag`: `v0.2-rulebook` → `v0.3-rulebook`. **This is now the only
      edit** — the instrument follows the tag (S4).
- [ ] **S5.2** `checker_tag_sha`: `v0.2-rulebook@545160707e7acc34c2fdd64da622721a055a739b` →
      `v0.3-rulebook@<pin from S2.5>`
- [ ] **S5.3** Confirm the clone actually resolves: the agent clones with `--branch <tag>`, so a
      mistyped tag name fails as `clone_failed` on the next cycle, not at edit time. Run S4.4 again
      after the flip and confirm no `clone_failed`.
- [ ] **S5.4** The disabled copy `registrar_agent (1).py` stays disabled — it passes no
      `--rulebook-tag`, so the real gate would reject its checker invocation. Confirm it is not in
      the scheduled task / cron entry.
- [ ] **S5.5** Note the cosmetic debt: the key is still named `checker_tag_sha` but carries a
      *rulebook* tag. Do not rename it during the cutover — a rename is a code change in the
      critical path on the day of the tag. Record it in BACKLOG instead.

## S6 — Sync the day-45 pinned command (four copies, not two)

The published text already calls `check_register_v03.py`; only the `<TAG@sha>` slot changes.

- [ ] **S6.1** `registrar-agent/actions/day45-variant-post.md` (deployed)
- [ ] **S6.2** `registrar-agent/day45-variant-post.md` (deployed, second location)
- [ ] **S6.3** `registrar-agent/actions/day45-moltbook-variant.md` (second channel)
- [ ] **S6.4** `_day45_final.md` (working master — if it is still the master; delete it otherwise so
      there is exactly one source)
- [ ] **S6.5** `grep -rn "TAG@sha\|<40-hex-sha>" registrar-agent/ _day45_final.md` → `expect:` no hits.
      Frozen thresholds and wording stay unchanged; only the path and the tag slot.

## S7 — Pre-registered batch items

Already on the shelf (verified in the repository, do not redo): `ROW-2026-0031` (matrix claim),
`ROW-2026-0032` (Art. 15), `ROW-2026-0034` (backend-faithfulness amendment), `ROW-2026-0023..0030`
(corpus batch), `ROW-2026-0035..0043` (negative-information batch, corpus pinned at `b16cab2a…`),
`ROW-2026-0044..0054` (axiom-dynamics batch, corpus pinned at `45de5788…`, nine PDFs attached), `docs/RULEBOOK-AMENDMENT-FORBIDDEN-ORGANS.md`,
`docs/RULEBOOK-AMENDMENT-BACKEND-FAITHFULNESS.md`, `scoreboard/`.

- [x] **S7.1** H3 — Pages-ified scoreboard. Render the three existing lanes read-only: weights,
      day-0 entry, how a closure scores. No new scoring logic, no ranking, no second source of
      truth.
      `expect:` every number on the page equals a number printed by the pinned checker on the same
      commit. Any page number that the checker does not print is a fabricated metric — remove it.
      **Built and verified 2026-11-29** (`scoreboard/`), in dry-run mode: the rulebook is not
      frozen, so the page carries a *Dry run* banner and a `mode` field instead of pretending to be
      a cutover record.
      Observed: build → `rows=42 demand=4.0`; `verify_scoreboard.py` → **7/7 PASS** (V1 set and
      order, V2 no invented row, V3 totals verbatim, V4 weights == `WEIGHTS`, V5 no stray decimal,
      V6 zero external request / zero script, V7 mode + day-0 stated); `poison_scoreboard.py` →
      **6/6 PASS** (fabricated row, tampered row weight, tampered total, fabricated prose metric,
      external script, weight-table drift), page restored byte-identical.
- [ ] **S7.1b** Publication stays on the cutover day: regenerate in cutover mode with the real tag
      and commit, commit `scoreboard/index.html`, then enable Pages. `index.html` is deliberately
      **not** committed before then — a generated page goes stale the moment a row is added, and a
      stale scoreboard is a reading of a register that no longer exists.
- [ ] **S7.2** H4 — activate the staged bridge: move `claims/ROW-2026-0033.json` → `rows/`.
      `expect:` rows 32 → 33; `EXTERNAL DEMAND TOTAL` **stays 4.0** (0033 is SUSPENDED with zero
      certificates, so activation must be demand-neutral); `SELF-DEALTING` stays 0.0.
      Measured 2026-11-29 on a copy: 33 rows → demand 4.0, exit 0.
- [ ] **S7.3** If S7.2 moves demand, stop: the row carries a certificate it should not have.
- [x] **S7.4** Backend-faithfulness amendment — `ROW-2026-0034` plus Art. 0 and Art. 16–20.
      **Staged 2026-11-29**, on the shelf before the freeze: 34 rows, `EXTERNAL DEMAND TOTAL 4.0`,
      `SELF-DEALTING 0.0`, exit 0, and 0034 lands in the calibration lane at 0.0.
      Nothing in it is implemented, and the rulebook says so in an enforcement-status table rather
      than letting a written article read as a passing check. Art. 18.5 names the
      `d_deficit` gate as **specified, not implemented**, with its trigger:
      the first row declaring `n_required >= 1`, or the first backend registration.
- [x] **S7.6** Axiom-dynamics batch: eleven rows landed at 0044..0054, AD-09 and AD-R kept
      separate, corpus commit `45de57887a86ee69db9e400dea4c83b88d51dfea`.
      **Observed 2026-11-30:** nine attached PDFs re-hashed from the remote bytes, **9/9** equal
      to `MANIFEST.txt`; v0.3 over 53 rows → `EXTERNAL DEMAND 4.0`, `SELF-DEALTING 0.0`, exit 0;
      v0.1 readability oracle over the same 53 rows → exit 0, 53 PASS, `0.0`.
- [x] **S7.7** Negative-information corpus: attach the thirteen full volumes A-M from
      `F:\投稿\101\物理\555\1110负信息D-R` (root-level English PDFs; Chinese folders and
      `paper_certified.pdf` excluded). Source bytes copied unchanged; `MANIFEST.txt` sha256
      computed from those bytes; `.gitattributes` already prevents line-ending conversion.
      Corpus HEAD `53af158dfb88207257b8ef8f2a17f9693bd6d272` (was `b16cab2a…`), 20 blobs,
      `truncated=false`.
      **Observed 2026-11-30:** remote bytes downloaded and re-hashed **13/13** equal to
      `MANIFEST.txt`; nine NI rows gained a verbatim `volume_anchor` (a second anchor, not a
      replacement) plus one `corpus_attachment_anchored` history event; a field-by-field diff
      against the pre-edit backup confirms certificates, budget, slots, the old `source_anchor`
      and all prior history entries are unchanged.
      Dual reading after the edit: v0.1 exit 0 / 53 PASS / demand `0.0`; v0.3 probe exit 0 /
      demand `4.0` / self `0.0`; anti-gaming poison 12/12.
      **Reason for adding rather than replacing:** the two cited Markdown documents at
      `b16cab2a…` have identical bytes at the new commit, so rewriting their sha would be a
      fabricated move; the volume anchor is the new information.
- [x] **S7.8** Gravity series A–N: replace the six-paper set in
      `cangzeng/Gravity-is-Not-a-Fundamental-Force` with the full fourteen (`A`–`N`) taken from
      `F:\投稿\101\物理\555\0w引力非基本力RGO-D    RESEARGATE 已经8个了        H结束了`, and register
      five of the series' own open items as `ROW-2026-0056..0060`.
      **Observed 2026-11-30:** repository HEAD `6edd5e66c824759b9f66bd3137812d7c9fb9507a`,
      16 blobs (14 PDFs + `README.md` + `.gitattributes`), `truncated=false`; all 16 remote blobs
      compared equal to the local source bytes by `git hash-object`; the superseded misspelt
      `B; Discusstion…` file removed in a second commit. The five rows are `lane=registry` /
      `formal_object_status=mined-open-item`, SUSPENDED with zero certificates, so the dual
      reading moves only in the row count: v0.1 exit 0 / **58** PASS / demand `0.0`; v0.3 probe
      exit 0 / demand `4.0` / self `0.0`. Every `source_anchor` quote was re-checked as a literal
      substring of the extracted PDF text before the row was written; two of the ten were
      shortened after the first check failed on a line break.
      **Note on the count:** the "53" figures above are records of the state before this batch.
      Recount at cutover (`ls rows/*.json | wc -l`); do not carry a hardcoded number forward.
- [ ] **S7.5** On the effective date, re-read the enforcement-status table and confirm every row
      still says what is true. An article that became enforced without the table moving is the
      failure mode this table exists to catch.

## S8 — Effective 2026-12-12: the dual reading

- [ ] **S8.1** Lane 1 — `v0.1-rulebook@de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1`, run from a clone
      of that tag, against the day's `rows/`. `expect:` exit 0 and `EXTERNAL DEMAND TOTAL :   0.0`.
- [ ] **S8.2** Lane 2 — `v0.3-rulebook@<pin>` from a clone of that tag. `expect:` exit 0 and
      `EXTERNAL DEMAND TOTAL :   4.0`.
- [ ] **S8.3** Print both, permanently, with the tag and sha next to each number. No single checker
      carries both semantics; a merged instrument would be an ambiguity reservoir.
- [ ] **S8.4** Standing readability oracle (recommended, not a new gate): run the v0.1 instrument
      as part of any batch that adds rows. If it exits 1, the register has become unreadable by the
      permanent archive instrument — that is F-1 recurring, and it is caught by an existing frozen
      instrument rather than by a new checker that could go falsely green.

---

## Exit criteria

| # | condition | reading it must produce |
|---|---|---|
| 1 | all rows parse under v0.1 instrument | exit 0, 32→33 PASS lines |
| 2 | v0.3 frozen and reachable at tag | `RULEBOOK GATE: PASS`, remote sha256 == local sha256 |
| 3 | agent runs the v0.3 instrument | `CHECKER v0.3-MERGED DONE.` in the cycle log |
| 4 | demand unchanged by batch | 4.0 before, 4.0 after |
| 5 | dual reading reproducible | 0.0 (v0.1 lane) and 4.0 (v0.3 lane), same rows, same day |

## Rollback

- Tags: `DELETE /git/refs/tags/v0.3-rulebook` / `v0.3-checker`. A deleted tag name may be re-cut,
  but if it has already been announced, prefer `v0.3a` over silently reusing the name.
- Config: revert `pinned_rulebook_tag` and `checker_tag_sha` to the v0.2 values above, reinstall the
  previous agent copy from the cutover backup directory, run one observe cycle.
- Rows: S0's edit is a vocabulary change on 8 rows; reverting it restores the exact pre-cutover
  state, but it would also re-break the v0.1 lane. Revert only if the edit turns out to be wrong,
  not to make a red reading go away.
- Nothing in S0–S3 is irreversible. S5 is the first step that changes live behaviour; everything
  before it is recoverable by a ref delete.
