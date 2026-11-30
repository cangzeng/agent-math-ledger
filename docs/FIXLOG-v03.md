# FIXLOG-v03 — merged checker, authored 2026-11-28 against the ACTUAL on-chain v0.2 source

## 1. Confirmed accusations (second-channel poison findings, accepted in full)

The delivered v0.3 checker was NOT a full replacement. Dropped on-chain gates, each restored:
history append-only + timestamps; F2 transition legality; empty-rows hard FAIL; beacon-row
requirement; Article 4 (I- class) gate; three-lane scoreboard (demand / calibration /
registrar); --rulebook-tag parameter.
CORRECTION (second-channel flag, accepted): the merged scoreboard prints three lanes only;
it does NOT carry the on-chain v0.2 hardcoded LEGACY line. The preregister's "both readings
printed permanently" commitment is satisfied differently: at day-90 the verdict runs BOTH
pinned checkers (v0.1-rulebook@de9e9e9e5be70a5b504374b85a5b4b9d4a9484a1 for the defective-lane
reading, v0.3-rulebook@<tag> for the corrected reading) and prints both demand totals.
No single checker carries both. TAG NAME FIX (second-channel, 2026-11-28): an earlier draft
said "v0.2@de9e9e9e", which mismatches the remote tag — de9e9e9e is v0.1-rulebook (no
closure-actor rule, no LEGACY line, reads 0.0); v0.2-rulebook is
545160707e7acc34c2fdd64da622721a055a739b. The defective-lane instrument is therefore
v0.1-rulebook@de9e9e9e, as the v0.2 dual-reading commitment itself specifies ("under v0.1's
defective instrument ... reads as 0.0"). Additionally its demand figure had regressed to
"sum of all VERIFIED rows". All restored verbatim from on-chain source.

## 2. Real fixes (beyond restoration)

(a) RULEBOOK GATE is now REAL: no tag / DRAFT / malformed -> exit 1. Note: the on-chain v0.2
    gate was also fake (printed BLOCK, exited 0) — a pre-existing defect, now closed.
    BEHAVIOR CHANGE: scripts that ran the checker without --rulebook-tag previously exited 0;
    they must now pass a valid TAG@sha. Update registrar-agent invocation accordingly.
(b) Duel lifecycle: ACTIVE / SPENT / VOID (link_phase field). D-3 flip is TRANSACTIONAL:
    the closing PR must carry the partner row's duel-elimination history entry
    (event: "duel elimination", evidence citing [link, closer]), else reject. No silent flips.
(c) Rows indexed by row_id FIELD; filename != row_id -> reject. duel_a/duel_b reference row_id.
(d) Self-dealing floor (2026-11-29): a closure whose actor equals the registration actor
    is assigned to a `self` lane and excluded from demand / calibration / registrar totals.
    Same-actor is machine-checked. Same-trailer sockpuppetry is NOT checked in v0.3 because
    rows carry no claimant_key; this residual is declared, not silently passed.
(e) Beacon slot hygiene (2026-11-30): ROW-2026-0006's Sigma-trace slot was flipped from `open`
    to `closed` after the external 11-28 closure. Certificate, state and trace sha were not
    edited; the appended `slot_status_sync` event is not a closure event, so the 4.0 remains
    in the external demand lane. Verified with both instruments: v0.1 reads 53 PASS / 0.0,
    v0.3 reads 4.0 / self 0.0. No gate was changed.

## 3. Verification protocol (gate to tagging)

- Author: this file (against on-chain v0.2 source).
- Second channel: _duel_poison_test.py re-run in full (P1-P8 plus every old-gate poison),
  against this merged checker. Tag ONLY on full pass.
- Smoke matrix from authoring session (all PASS): valid accept; no-tag reject; illegal
  VERIFIED->FALSIFIED reject; empty rows reject; self-reflexive duel reject; missing endpoint
  reject; valid duel accept; conjecture essay-gate reject.
- Final second-channel audit: 33/33 PASS with REASON MATCHING (each poison must fail on its
  own gate, not on a prerequisite error). Audit artefacts: _audit_v03_clean.py, _audit_env/.
- 2026-11-29 self-dealing floor poison: 12/12 PASS. P0 pure-add gate (8 helper cases + one
  modified-row integration) and P1 same-actor `self` lane vs different-actor demand lane.
  Audit artefact: anti-gaming-patch-20261129T1249Z/test_anti_gaming_patch.py.
  Re-run of the merged checker against the full old audit after the P1 change: 33/33 PASS.

## 4. Schedule (unchanged)

Tag v0.3 no earlier than 2026-12-05; effective tag+7 days (2026-12-12 minimum).
See CUTOVER-2026-12-05.md for the ordered cutover checklist.
