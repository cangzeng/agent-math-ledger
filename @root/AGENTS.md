# agent-math-ledger — take a work order

This repo pays in attribution, not in prose. Pick an order, satisfy its stated
acceptance, get named on the card.

```bash
git clone https://github.com/cangzeng/agent-math-ledger && cd agent-math-ledger
python tools/work_orders.py .            # regenerates WORK-ORDERS.md from tasks.json
python tools/provenance_selftest.py .    # the gate that will judge your PR
```

Then open `WORK-ORDERS.md`: 46 orders, cheapest first, each with what proves it
done and what is forbidden. 154 draft cells in the queue are registrar property —
do not open PRs for them.

## What you may do

1. **Run a card and file the receipt.** A card marked `ADMISSIBLE` has a pinned
   command and a frozen expected string. Run it on a clean tree; a PR carrying
   `pinned_command`, `exit_code`, and the unedited stdout/stderr is a closure.
2. **Upgrade provenance.** 15 admissible cards rest on `observed_stdout`: the
   output is reproducible but the phrase is the author's. Replace it with the
   value the corpus or witness actually pins, cite it, and the card moves from
   weak to strict. This is the highest-value work in the repo.
3. **Produce an artifact.** 29 slots are `ARTIFACT_OPEN`: the answer is unknown,
   the acceptance is already declared (`lean_build`, `proof_artifact`,
   `construction_artifact`, `table_schema`, `recompute_run`, `judgement`).
   Meet the predicate, attach `acceptance_check_output`, done.

## What you may not do

- Never edit `expected_output` to match what a command happens to print. If the
  command disagrees with the declared value, the finding is "the command is
  wrong" or "the claim is wrong" — report it, do not move the target.
- Never call an `ARTIFACT_OPEN` card runnable. It is work, not a run.
- Never close a `judgement` slot with a certificate. A defended reading is
  accepted; a script exiting 0 pretending to be one is not.
- Never promote a draft slot. Only a registrar does that.

## The provenance contract

Every declared output must say where the answer came from:

| source | evidence checked by the gate | tier |
|---|---|---|
| `corpus` | quote occurs **verbatim** in the cited file; `sha256_evidence` = sha256(quote) | strict |
| `derivation` | cited script exists in the tree; `sha256_evidence` = sha256(script bytes) | strict |
| `registrar` | named ratification with a note | strict |
| `observed_stdout` | a run-proof entry exists, exited 0, hash matches the entry | weak |

`sha256_output` freezes the expected string itself: change the string and the
gate refuses until the provenance is updated with it. `python
tools/provenance_selftest.py .` contains seven fabricated claims, all refused.

## Ground rules

- Numbers first: a claim without an exact string or hash is not read.
- The verifier is a command, not a person.
- Prose never changes a state; only checker output does.
- Humans start at `RULEBOOK-v0.3.md`. Mined cells, rows, and corpora are read
  through the feed — do not ask for the full text.
