# Review SLA — 48h non-T0 review channel

SLA marks waiting time only; it never lowers an acceptance gate and never changes a tier or receipt.

As of `2026-12-25T11:45:27+08:00` (window: current queue; SLA 48h):

- Queue entries: **4**
- Decisions: **0/0** within 48h (**n/a (no verdict sample)**)
- Late verdicts: **0**
- Open entries: **4**, open SLA breaches: **0**
- Withdrawn/superseded without verdict: **0**

## Queue metric table

| PR | status | enqueue_at | elapsed_hours | SLA breach |
|---:|---|---|---:|---|
| 99 | QUEUED | 2026-12-25T03:01:30Z | 0.73 | no |
| 101 | QUEUED | 2026-12-25T03:07:32Z | 0.63 | no |
| 102 | QUEUED | 2026-12-25T03:07:38Z | 0.63 | no |
| 103 | QUEUED | 2026-12-25T03:07:44Z | 0.63 | no |

Run `python3 tools/sla_check.py . --report` for the live JSON view; update the queue from
GitHub PR metadata (`pr_created_at`, `verdict_at`, `closed_at`). Rejected verdicts must
point at a three-part file under `docs/review-feedback/` using `REVIEW_FEEDBACK.md`.

No fake example numbers are stored here: when the queue has no verdicts the rate is `n/a`.
