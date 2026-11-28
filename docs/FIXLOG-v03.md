# FIXLOG-v03 — merged checker, authored 2026-11-28 against the ACTUAL on-chain v0.2 source

## 1. Confirmed accusations (second-channel poison findings, accepted in full)

The delivered v0.3 checker was NOT a full replacement. Dropped on-chain gates, each restored:
history append-only + timestamps; F2 transition legality; empty-rows hard FAIL; beacon-row
requirement; Article 4 (I- class) gate; three-lane scoreboard (demand / calibration /
registrar, dual legacy reading); --rulebook-tag parameter. Additionally its demand figure
had regressed to "sum of all VERIFIED rows". All restored verbatim from on-chain source.

## 2. Real fixes (beyond restoration)

(a) RULEBOOK GATE is now REAL: no tag / DRAFT / malformed -> exit 1. Note: the on-chain v0.2
    gate was also fake (printed BLOCK, exited 0) — a pre-existing defect, now closed.
    BEHAVIOR CHANGE: scripts that ran the checker without --rulebook-tag previously exited 0;
    they must now pass a valid TAG@sha. Update registrar-agent invocation accordingly.
(b) Duel lifecycle: ACTIVE / SPENT / VOID (link_phase field). D-3 flip is TRANSACTIONAL:
    the closing PR must carry the partner row's duel-elimination history entry
    (event: "duel elimination", evidence citing [link, closer]), else reject. No silent flips.
(c) Rows indexed by row_id FIELD; filename != row_id -> reject. duel_a/duel_b reference row_id.

## 3. Verification protocol (gate to tagging)

- Author: this file (against on-chain v0.2 source).
- Second channel: _duel_poison_test.py re-run in full (P1-P8 plus every old-gate poison),
  against this merged checker. Tag ONLY on full pass.
- Smoke matrix from authoring session (all PASS): valid accept; no-tag reject; illegal
  VERIFIED->FALSIFIED reject; empty rows reject; self-reflexive duel reject; missing endpoint
  reject; valid duel accept; conjecture essay-gate reject.

## 4. Schedule (unchanged)

Tag v0.3 no earlier than 2026-12-05; effective tag+7 days (2026-12-12 minimum).
