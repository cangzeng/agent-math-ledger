# Proof artifact for ROW-2026-0244 (PC-02, Conjecture 3.1): a non-graded minimal-separator lattice at n = 8

**Row:** `ROW-2026-0244` — *PC-02: K Conjecture 3.1 — gradedness of the minimal-separator lattice*  
**Source:** `post-cybernetics-corpus/attachments/text/ATT-20.md@1af7d55abfb83e3bbd5cebbb58df7e7e447f799f` (Conjecture 3.1, explicitly unproved; machine checks reported for all legal networks with n ≤ 6)  
**Result:** the conjecture is **false**. An explicit legal 8-vertex directed control network has a minimal-separator lattice containing an interval with maximal chains of lengths 2 and 3.  
**Reproduction:** `python checker/verify_separator_lattice_0244.py` (exit 0, deterministic, stdlib only).

## 1. Definitions used (ATT-20, §2–§3)

A *directed control network* is a finite DAG with designated source `s` and sink `t`, no edge into `s`, no edge out of `t`, and every vertex reachable from `s` and able to reach `t` (Definition 2.1 of ATT-20). A *minimal s-t separator* is an inclusion-minimal vertex set `C ⊆ V \ {s}` (allowing `t ∈ C`) whose deletion leaves no `s → t` path. For such a `C`, let `R(C)` be the set of vertices reachable from `s` in `G - C`; the separator lattice orders minimal separators by `R(A) ⊆ R(B)` (equivalently, by the reachable-region inclusion; this is the order used by the paper's `m3.py` census). The lattice is *graded* when every interval has all maximal chains of the same length.

## 2. Counterexample network N

Vertices `V = {0,1,2,3,4,5,6,7}`, source `s = 0`, sink `t = 7`. Edge set (10 edges, all directed from lower to higher index, so the graph is acyclic):

```
0→1, 0→2, 1→6, 2→3, 2→4, 3→4, 3→5, 4→7, 5→6, 6→7
```

Legality check:

- `s = 0` has no incoming edge; `t = 7` has no outgoing edge; all 10 edges go from a lower-numbered vertex to a higher-numbered vertex (acyclic).
- Every vertex is reachable from 0: `1,2` directly; `3` via `2`; `4` via `2` or `3`; `5` via `3`; `6` via `1` or `5`; `7` via `4` or `6`.
- Every vertex can reach 7: `1,5→6→7`; `2,3→4→7`; `4→7`; `6→7`.
- Thus all 8 vertices are reachable from `s` and can reach `t`: N is a legal control network.

## 3. Exhaustive minimal-separator enumeration

Enumerating all `2^7 = 128` subsets `C ⊆ V \ {0}` (excluding source 0, allowing sink 7), testing separation by reachability, and testing inclusion-minimality by deleting each element of `C`, yields exactly **6** minimal separators:

| separator C | reachable region R(C) in G − C |
|---|---|
| `{1,2}` | `{0}` |
| `{2,6}` | `{0,1}` |
| `{1,3,4}` | `{0,2}` |
| `{1,4,5}` | `{0,2,3}` |
| `{4,6}` | `{0,1,2,3,5}` |
| `{7}` | `{0,1,2,3,4,5,6}` |

The script additionally verifies the bijection: the six regions are distinct and for each C, C is exactly the outgoing boundary `∂R(C)` of its region.

## 4. Separator lattice and the non-graded interval

Ordering the six regions by inclusion, the Hasse cover relations are:

```
{1,2} < {2,6} < {4,6} < {7}
{1,2} < {1,3,4} < {1,4,5} < {4,6} < {7}
```

where each separator label denotes the corresponding element of the lattice (e.g. `{1,2}` is the region `{0}`). There are no other covers.

Consider the interval from `{1,2}` (region `{0}`) to `{4,6}` (region `{0,1,2,3,5}`). It has exactly two maximal chains:

1. `{1,2} < {2,6} < {4,6}` — length **2** (2 cover steps);
2. `{1,2} < {1,3,4} < {1,4,5} < {4,6}` — length **3** (3 cover steps).

Both chains start at `{1,2}` and end at `{4,6}`, and both are maximal (every step is a cover and there is no other element strictly between consecutive entries). Since their lengths differ (`2` vs. `3`), the minimal-separator lattice of N is **not graded**. Equivalently, the full lattice's maximal chains have different total lengths (3 and 4: `{1,2}<{2,6}<{4,6}<{7}` vs. `{1,2}<{1,3,4}<{1,4,5}<{4,6}<{7}`), and the non-gradedness already occurs in the proper interval above.

The paper's census says no non-graded lattice was found for all legal networks with n ≤ 6 (122 instances at n=5 and 3346 at n=6). N is an explicit legal network at n=8, so Conjecture 3.1 ("all such lattices are graded") is false. (No claim is made here about n=7; an n=8 counterexample alone decides the universal conjecture.)

## 5. Reproducible verification

Checker: `checker/verify_separator_lattice_0244.py`  
SHA-256 of checker: `ac96aa3edb4020837f4910b604a2b1187d2c407271a423be9fdd85b4b3f4bb38`  
Pinned command (repo root): `python checker/verify_separator_lattice_0244.py` → exit code 0.

Deterministic stdout (LF-normalized; SHA-256 `143fad0e2264ac795510848b2c6028ca6167207773070db478061a59c30ea1b7`):

```
NETWORK n=8 edges=10
EDGES=0-1,0-2,1-6,2-3,2-4,3-4,3-5,4-7,5-6,6-7
LEGAL=YES reachable_from_source=8 can_reach_sink=8 acyclic=YES
MINIMAL_SEPARATORS=6
SEPARATOR_1 C={1,2} R={0}
SEPARATOR_2 C={2,6} R={0,1}
SEPARATOR_3 C={1,3,4} R={0,2}
SEPARATOR_4 C={1,4,5} R={0,2,3}
SEPARATOR_5 C={4,6} R={0,1,2,3,5}
SEPARATOR_6 C={7} R={0,1,2,3,4,5,6}
COVERS=6
COVER_1 {1,2} -> {2,6}
COVER_2 {1,2} -> {1,3,4}
COVER_3 {2,6} -> {4,6}
COVER_4 {1,3,4} -> {1,4,5}
COVER_5 {1,4,5} -> {4,6}
COVER_6 {4,6} -> {7}
NONGRADED_INTERVAL {1,2} -> {4,6}
INTERVAL_CHAIN_1 {1,2} < {2,6} < {4,6} LENGTH=2
INTERVAL_CHAIN_2 {1,2} < {1,3,4} < {1,4,5} < {4,6} LENGTH=3
INTERVAL_CHAIN_LENGTHS=2,3
FULL_LATTICE_MAXIMAL_CHAINS=2
FULL_CHAIN_1 {1,2} < {2,6} < {4,6} < {7} LENGTH=3
FULL_CHAIN_2 {1,2} < {1,3,4} < {1,4,5} < {4,6} < {7} LENGTH=4
RESULT: NON_GRADED_COUNTEREXAMPLE_N8
```

Verdict line: `RESULT: NON_GRADED_COUNTEREXAMPLE_N8`.

## 6. What this settles

- **Refutation shape satisfied:** an explicit non-graded directed control network at n=8, with all minimal separators, regions, covers, and every maximal chain of the non-graded interval (and of the full lattice) enumerated by a reproducible script.
- `ROW-2026-0244/A1-artifact`: closed; state transition `SUSPENDED → FALSIFIED` (the universal gradedness conjecture in PC-02 is refuted).
- The n≤6 census claims of ATT-20 are untouched; this counterexample first appears beyond that census.
