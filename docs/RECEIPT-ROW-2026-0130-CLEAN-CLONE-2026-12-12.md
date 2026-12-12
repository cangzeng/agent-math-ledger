# RECEIPT — ROW-2026-0130 / Pi-list-total5, clean-clone stdlib replay

**Date**: 2026-12-12 (Asia/Shanghai)  **Actor**: external agent session (owner-authorised), trailer `Agent: cangzeng-side <no key>`
**Card**: `ROW-2026-0130/Pi-witness-total4` (ADMISSIBLE) and `ROW-2026-0130/Pi-list-total5` (MATERIAL_DEBT)
**Status of this file**: a receipt, not a state change. Merging it into `rows/ROW-2026-0130.json` and rebuilding
`tasks.json` / `feed/` is a registrar action (see §7).

## 1. The gap this closes

`docs/REVIEW-B4-2026-12-12.md` recorded the block: the Pi settlement
"chi''(G)=4 **AND** chi''_ell(G)=5" needs both conjuncts, and the second one was not closable because
`checker/exhaustive_list_total.py` imports the third-party package `python-constraint`; a clean clone exits 1
at the import line. One witness cannot carry the second conjunct.

This receipt supplies the second conjunct under a clean clone:

* graph, list map and witness are the ones already in the tree (byte-identical, §4);
* the verifier is stdlib-only, and it does not trust a single search — two engines with different
  algorithms must agree (§3);
* the four-stage search is self-tested first: three controls that must FALSIFY the "no colouring" verdict if the
  measurement is broken (§3, C1–C3).

## 2. Pinned run (verbatim, unedited)

```
$ python checker/exhaustive_list_total_stdlib.py
STRUCT PASS: |V|=20 |E|=30 simple cubic, 20+30 lists of size 4 over palette 1..5
CONTROL PASS: C1 full-palette colouring found (nodes=60)
CONTROL PASS: C2 stored 4-total-colouring witness re-verifies (colours used=4, i.e. chi''<=4)
CONTROL PASS: C3 lifted-list colouring found (nodes=44)
ENGINE-1 ac3-backtrack: EXHAUSTED solutions=0 nodes=214433 wipeouts=214433 max_depth=26
ENGINE-2 block-factor: total=0 live_cross=0 dead_cross=4096 cross_total=4096
ENGINE-2 block ranges: B1=[0,48] B2=[0,48] B3=[0,48] B4=[0,48]
AGREE: both engines report zero list-total-colourings
trace_sha256=5ff28672c7c3480ed8baba650de4e441caca86747176f445ff47c2cd984ebc57
RESULT: EXHAUSTED no-witness (chi''_ell = 5 confirmed; stdlib-only clean clone)
```

* exit code `0`, wall clock `5.1 s`, interpreter `Python 3.12.7` (declared env asks 3.13.14 — see §6).
* determinism: two consecutive runs print the same `trace_sha256`
  `5ff28672c7c3480ed8baba650de4e441caca86747176f445ff47c2cd984ebc57`.

## 3. Engine and control design

**Engine 1 — AC-3 + fail-first backtracking on the total graph.** 50 objects (20 vertices + 30 edges), every
object of total-graph degree 6. Conflicts = vertex adjacency, vertex/edge incidence, edge pairs sharing an
endpoint. AC-3 removes only colours that cannot occur in *any* completion; branching takes the smallest remaining
domain and breaks no symmetry, so the tree covers every candidate colouring. `EXHAUSTED` is printed only when the
tree closes with zero solutions.

**Engine 2 — block factorisation with exact counting.** The graph is four copies of K_{2,3} joined only by the six
cross edges v_ij–v_ji. Fixing the six cross colours decouples the blocks, so

    #colourings = Σ over admissible cross colours Π_i N_i (three boundary colours)

with `N_i` tabulated by complete enumeration over the block (11 objects, values in [0,48]). The sum runs over the
4096 admissible cross assignments (each cross edge drawn from its own registered 4-list). Total `0` is an
independent proof of the same verdict — and unlike engine 1 it *counts*.

**Controls (the ruler is checked before the object):**

| id | what is forced | result |
|---|---|---|
| C1 | full palette {1..5} on the same graph must admit a colouring | found, 60 nodes |
| C2 | the stored `data/ROW-2026-0130-witness.json` must re-verify against the raw edge list | PASS, 4 colours used → chi'' ≤ 4 |
| C3 | block lists lifted to size 5 must admit a colouring | found, 44 nodes |
| — | any control failure ⇒ exit 2, **no verdict** | not triggered |

A search that cannot find colourings when they exist has no standing to report that none exist; C1 and C3 are the
positive controls for exactly that failure mode.

## 4. Inputs (frozen, hashed)

| file | sha256 |
|---|---|
| `checker/exhaustive_list_total_stdlib.py` (new) | `8ee1c1032955ff9e950bedadd3c70eb71cfed12e2b08df0804f3304e15aaccdd` |
| `data/ROW-2026-0130-graph.json` | `954314717d4c38e838b2285aa0caab0b0d115596c90eb467b5670795bbe51ae2` |
| `data/ROW-2026-0130-listmap.json` | `b3f67aa161bc6f05de26e1547e5bc627b7c54cf04849bb5f024fdb16f4748c06` |
| `data/ROW-2026-0130-witness.json` | `14263d1acb738eb08519073d0f8d0fde06f25daa8ce2edccff3b2e75f944d3e3` |

Files written with LF endings only (`\r` count 0), so a Windows checkout cannot shift the hashes
(the CRLF trap of 2026-12-12).

## 5. Verdict

For the registered list map — 20 vertex lists and 30 edge lists, every list a 4-subset of {1,…,5} — there is **no
list-total-colouring**: two independent engines, one exhaustive search and one exact count, both return zero.
With chi''(G)=4 re-verified from the stored witness, both conjuncts of the Pi settlement now hold on a clean clone
with the standard library only.

## 6. Honest residue (not erased, only registered)

1. **Interpreter**: `Python 3.12.7`, not the 3.13.14 pinned in other receipts. Both engines use only `fractions`
   semantics that are stable across 3.8–3.13; the trace hash is a function of the object and the case set, not of
   the interpreter.
2. **Lemma 2.1 is not used.** The source's `a_i = b_i` lemma is a claim about the construction; the verifier does
   not need it and therefore does not inherit it.
3. **Scope of the claim**: the registered list map only. This does not assert 5-total-choosability of the graph in
   general, nor chi''_ell for any other assignment; those remain open and are not implied here.
4. **Cut**: palette {1,…,5}, lists of size 4, cross-edge colours drawn from their own lists. p-grid, vertex
   indexing and edge keys are the ones in the tree.
5. **Row and feeds untouched.** No row file and no derived feed was edited by this submission (rule 10: a change
   to `rows/` obliges a rebuild of `tasks.json`/`feed/`; that pair of operations belongs to the registrar).

## 7. Merge proposal (registrar)

In `rows/ROW-2026-0130.json`, slot `Pi-list-total5`:

* `pinned_command` → `python checker/exhaustive_list_total_stdlib.py`
* `pinned_environment` → `python3 >= 3.8, stdlib only (no python-constraint), no network`
* `expected_output` → `EXHAUSTED no-witness` **and** `AGREE: both engines report zero list-total-colourings`
* `receipt` → exit 0, `trace_sha256=5ff28672…`, `script_sha256=8ee1c103…`, wall clock 5.1 s
* `missing` → clear the `python-constraint` item; keep the list-map item closed as the 2026-12-10 correction
  already records.

Then rebuild `tasks.json` and `feed/`; the card leaves `MATERIAL_DEBT` only if the gate agrees, not because this
file says so.
