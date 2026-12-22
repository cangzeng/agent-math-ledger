# RULEBOOK-v0.3 amendment — EXT-FC S2 demand pricing

Status: **live supplement to Art. 9 (scoring), 2026-12-20.** The frozen
`v0.3-rulebook` document and its tag (`e2ecbf2f991ab081b5565a88e69ff5f607650ef7`)
are unchanged; this file records the pricing rule the leaderboard enforces for the
external DeepMind Formal Conjectures lane.

## EXT-FC S2 pricing (Art. 9 supplement)

1. An EXT-FC card closed in `external-deepmind/cards.json` with `state = CLOSED`,
   `closure.verified_by = lean`, and an admissible submission overlay
   (`submissions/<card_id>/origin.json` + `judge.json` agreeing on card id, statement
   hash, and independently recomputed target-body hash) earns **10.0** demand credit
   per card. This is the same band as a research-grade machine-checked closure: S2
   is a compiled verdict, not a promise or a statement.
2. An S1-only artifact (`ARTIFACT_STATED`) earns **0.0** and is receipt-only. A compliant S1-only submission may land in the repository as an `ARTIFACT_STATED` overlay with `closure_allowed=false`, `verified_by=structure-only`, and `stage_progress=S1-STATED`; it never closes a card and never enters demand. A `CLOSED` card whose closure record is not `verified_by: lean` is refused by the lane; it never enters demand.
3. Actor attribution is read from `submissions/<card_id>/origin.json`'s `submitter`
   and must resolve against `data/keys-registry.json`. Related actors remain listed
   with credit zeroed under Art. 9.
4. Accounting identity enforced by `tools/build_leaderboard.py`:

   `total_credit = demand_total_from_checker + 10.0 × ext_fc_s2_closed`

   The ROW demand component continues to equal the checker's
   `EXTERNAL DEMAND TOTAL`; any mismatch refuses to write the board.
5. Refusal controls live with the lane: `build_external_deepmind.py --poison`
   covers forged `verified_by=structure-only`, card-id mismatch, statement target
   hash drift, and rewritten statement hash; `build_leaderboard.py --poison` covers
   refusal of a structure-only CLOSED card and the positive 10.0 control.