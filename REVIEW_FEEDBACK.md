# REVIEW_FEEDBACK — three-part rejection feedback

This is the required template for every `VERDICT_REJECTED` entry in
`data/review-queue.json`. Copy it to `docs/review-feedback/PR-<number>.md` and
fill all three sections; `tools/sla_check.py` refuses a rejected queue entry
whose feedback file is missing or lacks any of the three headings.

SLA only marks waiting time. This template does not change any acceptance
gate, tier, receipt, or credit.

## 1. Gate

Which gate/checker clause refused the submission (exact code/path/line):
`<e.g. tools/formalization_check.py F4, or checker/check_submission.py: ...>`

## 2. Why

Why the submitted artifact failed that clause, using the raw validator output:
`<quote the error/refusal and the concrete gap>`

## 3. Next

The smallest concrete next step that would pass (or which ID/tier is the
correct lane instead):
`<one action, with exact command/path>`