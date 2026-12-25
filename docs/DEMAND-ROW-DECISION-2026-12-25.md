# Demand-row decision, 2026-12-25 (step 5)

**Decision: add 0 new demand rows this round.** The v2 order allowed at most one; no candidate cleared the pre-registration bar without inventing a baseline or duplicating an existing row.

## Candidates checked and refused

- **ROW-2026-0399 (Schur S(6))**: withdrawn; it duplicates `proposals/DRAFT-B1-prime-schur-s6.json` (PR #79). B1′ remains blocked on the unissued program-container amendment (PC4 row type, P-5 container).
- **Ramsey R(5,5) upper-bound attack (v1 item 0400)**: the v1 wording mixed a K_47 2-colouring (a lower-bound witness) with an upper-bound certificate; no baseline anchor was read in this session, so no row is written.
- **Golomb OGR-28 (v1 item 0401)**: distributed.net proved length 585 optimal for 28 marks (OGR-28 completed 2022; marks 0 3 15 41 66 95 97 106 142 152 220 221 225 242 295 330 338 354 382 388 402 415 486 504 523 546 553 585; source: https://blogs.distributed.net/ and https://mathworld.wolfram.com/GolombRuler.html). A “shorter ruler” row would ask for a certificate contradicting a published exhaustive proof; not a demand row.
- **A1′ copy (target 513→514 or another cap-set threshold)**: would duplicate ROW-2026-0398's object and split search effort before 513 is settled; refused.

## Three-question answer fixed by the ROW-2026-0398 template (PR #80)

1. **What does `pinned_command` run with no witness?** A graded calibration ladder: `python3 checker/cap_set_f3_8.py --calibrate` exits 0 printing `CAP_SET_F3_8_CALIBRATION_PASS checks=4 target=513 status=NO-WITNESS`. The output is a well-defined `NO-WITNESS`, not a selftest passed off as a solution. `CAP_SET_F3_8_PASS` requires a >=513-point witness and is the only closure token.
2. **Are there graded small targets?** Yes: the ladder accepts a known 4-cap and 9-cap (both embedded in F_3^8), rejects a 10-point set with a closed line `(0,0,0)+(0,0,1)+(0,0,2)=0`, and rejects the 9-cap against target 10. The small-case receipts are recorded in `data/run-proof.json` as `calibration_only_not_closure`.
3. **Paper-T0 / dead-inventory risk check:** `T0` certifies only that the calibration command runs twice on a clean clone; it does not certify a 513-cap exists. `rows/ROW-2026-0398.json` stays `certificate_status.state=SUSPENDED`, `proposition_registration.status=unestablished`, carries `receipt_class=calibration_only_not_closure` and `calibration_ladder.paper_t0_risk`, and requires witness PASS for closure.

Any future demand row must repeat these three fields and add a frozen baseline anchor, self-forbidden clause, refutation shape, failure zero-pricing, and checker selftest before registration.
