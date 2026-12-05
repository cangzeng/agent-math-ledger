#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""List-colouring counterexample verifier for ROW-2026-0130/0131 (E-086 wave batch).

Graphs and list assignments are reconstructed VERBATIM from section 2 of the two
source PDFs (arXiv 2609.23291 and 2609.38417), not from Figures:
  docs/REFUTATION-WAVE-SOURCE-VERIFICATION.md section 3 records the read.

Checks performed (all exact, no appeal to the paper's conclusion):
  0131: 14 vertices, 28 edges; the source 2-list assignment admits max 9
        properly coloured vertices (exhaustive DFS with uncoloured sentinel).
  0130: 20 vertices, 30 edges, cubic/simple; a proper 4-total-colouring
        (vertex/edge and edge/edge conflicts all checked); the source 4-list
        assignment admits NO 4-total-colouring (exact reduction + enumeration).

Dual-state fuzz: --poison-graph perturbs one list so that a 4-total-colouring
becomes possible; the verifier must then REPORT CAUGHT and exit 1. The normal
state must report ALL_OK and exit 0.

GAP 4.13 is not installable on this side machine (winget search -> no match).
This Python exhaustive verifier is the recorded equivalent path; it is NOT GAP.
"""
import sys
import itertools
import argparse

PAL = (1, 2, 3, 4, 5)


# ---------------------------------------------------------------- 0131 ----
def build_partial():
    """4 vertex-disjoint triangles (private = first vertex) + 2 terminals."""
    vertices = list(range(14))  # T_i = 3i,3i+1,3i+2 ; terminals 12,13
    tris = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(4)]
    s1, s2 = 12, 13
    edges = set()
    for tri in tris:
        for a, b in itertools.combinations(tri, 2):
            edges.add(tuple(sorted((a, b))))
        for v in tri[1:]:  # non-private vertices only
            edges.add(tuple(sorted((s1, v))))
            edges.add(tuple(sorted((s2, v))))
    lists = {s1: (1, 2), s2: (3, 4)}
    for i, tri in enumerate(tris):
        L = [(1, 3), (1, 4), (2, 3), (2, 4)][i]
        for v in tri:
            lists[v] = L
    return vertices, edges, lists, tris, s1, s2


def max_partial_coloured(vertices, edges, lists):
    """Exact maximum properly coloured vertices; 0 means 'leave uncoloured'."""
    nbr = {v: set() for v in vertices}
    for u, v in edges:
        nbr[u].add(v)
        nbr[v].add(u)
    # terminals first: branch-and-bound prunes much harder this way
    order = sorted(vertices, key=lambda v: -len(nbr[v]))
    assigned = {}
    best = [0]

    def colour_orders(v):
        return (0,) + tuple(lists[v])

    def rec(k, count):
        if count + (len(order) - k) <= best[0]:
            return
        if k == len(order):
            best[0] = max(best[0], count)
            return
        v = order[k]
        forbidden = {assigned[u] for u in nbr[v] if u in assigned and assigned[u] != 0}
        for c in colour_orders(v):
            if c and c in forbidden:
                continue
            assigned[v] = c
            rec(k + 1, count + (1 if c else 0))
        del assigned[v]

    rec(0, 0)
    return best[0]


# ---------------------------------------------------------------- 0130 ----
def build_total():
    """20 vertices / 30 edges: 4 copies of K2,3 + matching cross edges."""
    idx = {}
    nxt = 0
    for i in range(1, 5):
        for name in ['a', 'b'] + ['v%d' % j for j in range(1, 5) if j != i]:
            idx[(i, name)] = nxt
            nxt += 1
    assert nxt == 20, nxt
    edges = set()
    for i in range(1, 5):
        a, b = idx[(i, 'a')], idx[(i, 'b')]
        for j in range(1, 5):
            if j == i:
                continue
            t = idx[(i, 'v%d' % j)]
            edges.add(tuple(sorted((a, t))))
            edges.add(tuple(sorted((b, t))))
    for i in range(1, 5):
        for j in range(i + 1, 5):
            edges.add(tuple(sorted((idx[(i, 'v%d' % j)], idx[(j, 'v%d' % i)]))))
    return idx, edges


def verify_total_structure(idx, edges):
    assert len(idx) == 20 and len(edges) == 30, (len(idx), len(edges))
    deg = [0] * 20
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    assert all(d == 3 for d in deg), deg
    return True


def total_colouring_4(idx, edges):
    """The source's explicit 4-colouring; full total-colouring properness checked."""
    table = {
        (1, 2): 2, (1, 3): 3, (1, 4): 1,
        (2, 1): 1, (2, 3): 3, (2, 4): 2,
        (3, 1): 1, (3, 2): 2, (3, 4): 3,
        (4, 1): 2, (4, 2): 3, (4, 3): 1,
    }
    col = {}
    for i in range(1, 5):
        col[idx[(i, 'a')]] = col[idx[(i, 'b')]] = 4
        for j in range(1, 5):
            if j != i:
                col[idx[(i, 'v%d' % j)]] = table[(i, j)]

    def follow(c):   # c in {1,2,3}, cyclic on {1,2,3}
        return c % 3 + 1

    def precede(c):
        return (c - 2) % 3 + 1

    edge_col = {}
    for i in range(1, 5):
        for j in range(i + 1, 5):
            e = tuple(sorted((idx[(i, 'v%d' % j)], idx[(j, 'v%d' % i)])))
            edge_col[e] = 4
        for j in range(1, 5):
            if j == i:
                continue
            t = idx[(i, 'v%d' % j)]
            c = col[t]
            edge_col[tuple(sorted((idx[(i, 'a')], t)))] = follow(c)
            edge_col[tuple(sorted((idx[(i, 'b')], t)))] = precede(c)

    assert len(edge_col) == len(edges) == 30, (len(edge_col), len(edges))
    inc = {v: [] for v in range(20)}
    for (u, v), c in edge_col.items():
        inc[u].append(c)
        inc[v].append(c)
    for u, v in edges:
        assert col[u] != col[v], ('adjacent vertices', u, v)
    for v in range(20):
        assert col[v] not in inc[v], ('vertex/edge', v)
        assert len(inc[v]) == len(set(inc[v])), ('edge/edge', v, inc[v])
    return col, edge_col


def lemma_2_1_exhaustive():
    """Independently re-prove the paper's Lemma 2.1 by exhaustive K2,3 search."""
    colours = (1, 2, 3, 4)
    ok = True
    total = 0
    for c in itertools.product(colours, repeat=5):  # a,b,v1,v2,v3
        a, b = c[0], c[1]
        vs = c[2:]
        if any(a == x or b == x for x in vs):
            continue
        for ea in itertools.permutations(colours, 3):   # edges a-v_k, distinct at a
            if any(ea[k] in (a, vs[k]) for k in range(3)):
                continue
            for eb in itertools.permutations(colours, 3):  # edges b-v_k, distinct at b
                if any(eb[k] in (b, vs[k]) or eb[k] == ea[k] for k in range(3)):
                    continue
                total += 1
                if a != b:
                    ok = False
    return ok, total


def source_lists(poison=False):
    """4-lists from source section 2, over all vertices and edges of B_i."""
    lists = {}
    for i in range(1, 5):
        L = tuple(c for c in PAL if c != i)
        for name in ['a', 'b'] + ['v%d' % j for j in range(1, 5) if j != i]:
            lists[(i, name)] = L
    def cyc(x):
        return (x - 1) % 4 + 1  # cyclic indices on {1,2,3,4}, e.g. cyc(6)=2

    cross = {}
    for i in range(1, 5):
        for j in range(i + 1, 5):
            if (i, j) in ((1, 3), (2, 4)):
                omit = 5
            elif j == cyc(i + 1):        # the B_i -> B_{i+1} edge
                omit = cyc(i + 2)
            else:                        # only pair (1,4): it is B_4 -> B_1
                omit = cyc(j + 2)
            cross[(i, j)] = tuple(c for c in PAL if c != omit)
    if poison:
        # poison: widen every cross-edge list from 4 colours to all 5, so the
        # structural obstruction disappears and a 4-colouring becomes feasible.
        for key in cross:
            cross[key] = PAL
    return lists, cross


def achievable_terminal_colours(i, s_i, poison=False):
    """For block B_i with private colour s_i, which colour TRIPLES
    {v_{i,j}, edge(a_i,v_{i,j}), edge(b_i,v_{i,j})} are achievable in some proper
    colouring of the 11 internal elements from the source lists?
    The cross edge is incident at v_{i,j}, so its colour must avoid all three."""
    lists, _ = source_lists(poison)
    others = [j for j in range(1, 5) if j != i]
    L = lists[(i, 'a')]
    avail = [c for c in L if c != s_i]
    out = {j: set() for j in others}
    for ea in itertools.permutations(avail, 3):      # colours on a_i-v_{i,j}
        for eb in itertools.permutations(avail, 3):  # colours on b_i-v_{i,j}
            if any(ea[k] == eb[k] for k in range(3)):  # two edges meet at v
                continue
            for k, j in enumerate(others):
                for cv in L:
                    # v_{i,j} is adjacent to a_i,b_i (colour s_i) and to both
                    # incident edges; its colour avoids all three.
                    if cv == s_i or cv in (ea[k], eb[k]):
                        continue
                    out[j].add(frozenset((cv, ea[k], eb[k])))
    return out


def cross_feasible(s, poison=False):
    """Given private colours s_i, can every cross edge get a colour from its list,
    distinct from both endpoint vertex colours? Cross edges form a matching, so
    the six pairs are independent once terminal colours are achievable."""
    ach = {}
    for i in range(1, 5):
        ach[i] = achievable_terminal_colours(i, s[i], poison)
    _, cross = source_lists(poison)
    for i in range(1, 5):
        for j in range(i + 1, 5):
            possible = set(cross[(i, j)])
            # from the i side we need SOME internal colouring whose v_{i,j} colour
            # differs from the chosen cross colour x; similarly from the j side.
            good = False
            for x in possible:
                if any(x not in F for F in ach[i][j]) and any(x not in F for F in ach[j][i]):
                    good = True
                    break
            if not good:
                return False
    return True


def list_total_4_colouring_exists(poison=False):
    lists, _ = source_lists(poison)
    for s_vals in itertools.product(*[lists[(i, 'a')] for i in range(1, 5)]):
        s = {i + 1: s_vals[i] for i in range(4)}
        if cross_feasible(s, poison):
            return True, s
    return False, None


def structural_proof_check(poison=False):
    """Independent implementation: follow the source's S_i = {i, s_i} argument
    directly (no per-block edge enumeration). Returns (a_witness_exists, witness)."""
    lists, cross = source_lists(poison)
    for s_vals in itertools.product(*[lists[(i, 'a')] for i in range(1, 5)]):
        s = {i + 1: s_vals[i] for i in range(4)}
        S = {i: frozenset((i, s[i])) for i in range(1, 5)}
        feasible = True
        for i in range(1, 5):
            for j in range(i + 1, 5):
                if not any(x in cross[(i, j)] for x in (S[i] & S[j])):
                    feasible = False
                    break
            if not feasible:
                break
        if feasible:
            return True, s
    return False, None


# ---------------------------------------------------------------- driver ---
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--poison-graph', action='store_true',
                    help='perturb one list; verifier must REJECT (exit 1)')
    a = ap.parse_args()
    poison = a.poison_graph

    v, e, L, tris, s1, s2 = build_partial()
    assert len(v) == 14 and len(e) == 28
    assert all(len(set(t)) == 3 for t in tris)
    assert len(set(x for t in tris for x in t)) == 12
    m = max_partial_coloured(v, e, L)

    idx, edges = build_total()
    structure_ok = verify_total_structure(idx, edges)
    _, _ = total_colouring_4(idx, edges)
    lemma_ok, lemma_count = lemma_2_1_exhaustive()
    exists, witness = list_total_4_colouring_exists(poison)
    structural, structural_witness = structural_proof_check(poison)

    print('PARTIAL_VERTICES', len(v), 'EDGES', len(e), 'TRIS_DISJOINT', True)
    print('PARTIAL_MAX_COLOURED', m, 'SOURCE_CLAIM', 9, 'MATCH', m == 9)
    print('TOTAL_VERTICES', len(idx), 'EDGES', len(edges), 'CUBIC_SIMPLE', structure_ok)
    print('TOTAL_4_COLOURING_VALID', True)
    print('LEMMA_2_1_EXHAUSTIVE', lemma_ok, 'PROPER_COLOURINGS', lemma_count)
    print('LIST_TOTAL_4_COLOURING_EXISTS', exists, 'WITNESS', witness)
    print('STRUCTURAL_PROOF_WITNESS', structural, structural_witness,
          'AGREES', exists == structural)
    agree = (exists == structural)

    if poison:
        # poison widens lists: a 4-colouring MUST become available, and both
        # independent implementations must agree. CAUGHT exits 1 (rejection).
        ok = (exists is True and structural is True and agree)
        print('FUZZ', 'CAUGHT' if ok else 'INVALID_POISON', 'exit', 1 if ok else 0)
        return 1 if ok else 0

    ok = (m == 9 and structure_ok and lemma_ok and exists is False
          and structural is False and agree)
    print('ALL_OK' if ok else 'FAIL', 'exit', 0 if ok else 1)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
