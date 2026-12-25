# Review feedback archive

One file per rejected PR: `PR-<number>.md`.

Copy the three headings from [`../../REVIEW_FEEDBACK.md`](../../REVIEW_FEEDBACK.md):

1. `## 1. Gate` — exact gate/checker clause
2. `## 2. Why` — why it failed, quoting the raw validator output
3. `## 3. Next` — smallest concrete next step

`data/review-queue.json` entry with `status: VERDICT_REJECTED` must carry
`feedback_ref: "docs/review-feedback/PR-<number>.md"`; `tools/sla_check.py`
checks the file and all three headings. Accepted or active entries must not
carry `feedback_ref`.

Do not overwrite an earlier PR's feedback file. Do not edit the gate result in
the feedback file; quote the raw command output.