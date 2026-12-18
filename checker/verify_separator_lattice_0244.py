#!/usr/bin/env python3
"""checker/verify_separator_lattice_0244.py

Counterexample to Conjecture 3.1 (gradedness of the minimal-separator lattice)
of post-cybernetics-corpus ATT-20, at n = 8.

The script verifies that the 8-vertex control network N below is legal in the
sense of Definition 2.1 of ATT-20, enumerates *all* minimal s-t vertex
separators (excluding s, allowing t) by exhaustive subset search over V\\{s},
computes every reachable region R(C), constructs the separator lattice order
R(A) subseteq R(B), computes all cover relations, and enumerates every maximal
chain in the non-graded interval [ {1,2}, {4,6} ] as well as every maximal
chain of the whole lattice. It exits 0 only if the non-gradedness assertions
hold.

Stdlib only; deterministic.
"""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")


N = 8
SOURCE = 0
SINK = 7
EDGES = [
    (0, 1), (0,2), (1,6), (2,3), (2,4),
    (3,4), (3,5), (4,7), (5,6), (6,7),
]


def setup():
    out = [0] * N
    inn = [0] * N
    for u, v in EDGES:
        out[u] |= 1 << v
        inn[v] |= 1 << u
    return out, inn


def reach(adj, start, allowed):
    r = start
    frontier = start
    while frontier:
        b = frontier & -frontier
        frontier -= b
        i = b.bit_length() - 1
        nxt = adj[i] & allowed & ~r
        r |= nxt
        frontier |= nxt
    return r


def bits(mask):
    return [i for i in range(N) if (mask >> i) & 1]


def setstr(mask):
    return "{" + ",".join(str(i) for i in bits(mask)) + "}"


def main():
    out, inn = setup()
    allmask = (1 << N) - 1
    source_bit = 1 << SOURCE
    sink_bit = 1 << SINK

    # Definition 2.1 checks: acyclic (all edges go from lower to higher
    # vertex here), source has no incoming edge, sink has no outgoing edge,
    # every vertex reachable from s and can reach t.
    acyclic = all(u < v for u, v in EDGES)
    no_in_source = all(v != SOURCE for u, v in EDGES)
    no_out_sink = all(u != SINK for u, v in EDGES)
    reach_s = reach(out, source_bit, allmask)
    reach_t = reach(inn, sink_bit, allmask)
    legal = (acyclic and no_in_source and no_out_sink and
             reach_s == allmask and reach_t == allmask)
    print("NETWORK n=%d edges=%d" % (N, len(EDGES)))
    print("EDGES=" + ",".join("%d-%d" % (u, v) for u, v in EDGES))
    print("LEGAL=%s reachable_from_source=%d can_reach_sink=%d acyclic=%s" % (
        "YES" if legal else "NO",
        bin(reach_s).count("1"), bin(reach_t).count("1"),
        "YES" if acyclic else "NO"))
    if not legal:
        print("RESULT: NETWORK_NOT_LEGAL")
        return 1

    # Exhaustively enumerate ALL separators C subseteq V\{s}; keep minimal.
    verts = [v for v in range(N) if v != SOURCE]
    seps = []
    for sub in range(1 << len(verts)):
        C = 0
        for idx, v in enumerate(verts):
            if (sub >> idx) & 1:
                C |= 1 << v
        # separator iff t is not reachable from s in G - C
        if reach(out, source_bit, allmask & ~C) & sink_bit:
            continue
        # minimal iff for every x in C, C\{x} is not a separator
        minimal = True
        x = C
        while x:
            b = x & -x
            x -= b
            if not (reach(out, source_bit, allmask & ~(C ^ b)) & sink_bit):
                minimal = False
                break
        if minimal:
            seps.append(C)

    regions = {C: reach(out, source_bit, allmask & ~C) for C in seps}
    # bijection check: distinct regions and C = outgoing boundary of R(C)
    assert len(seps) == len(set(regions.values()))
    for C in seps:
        R = regions[C]
        bd = 0
        for u in bits(R):
            bd |= out[u] & ~R
        assert bd == C, (bits(C), bits(R), bits(bd))

    seps.sort(key=lambda C: (regions[C].bit_count(), regions[C]))
    print("MINIMAL_SEPARATORS=%d" % len(seps))
    for k, C in enumerate(seps, 1):
        print("SEPARATOR_%d C=%s R=%s" % (k, setstr(C), setstr(regions[C])))

    # Poset order: A <= B iff R(A) subseteq R(B).
    m = len(seps)
    le = [[False] * m for _ in range(m)]
    for i in range(m):
        for j in range(m):
            if i != j and (regions[seps[i]] & ~regions[seps[j]]) == 0:
                le[i][j] = True
    cover = [[False] * m for _ in range(m)]
    for i in range(m):
        for j in range(m):
            if le[i][j] and not any(le[i][k] and le[k][j]
                                    for k in range(m) if k not in (i, j)):
                cover[i][j] = True

    pairs = [(i, j) for i in range(m) for j in range(m) if cover[i][j]]
    print("COVERS=%d" % len(pairs))
    for k, (i, j) in enumerate(pairs, 1):
        print("COVER_%d %s -> %s" % (k, setstr(seps[i]), setstr(seps[j])))

    def chains_between(i, j, path):
        if i == j:
            return [path]
        res = []
        for k in range(m):
            if cover[i][k] and (k == j or le[k][j]):
                res.extend(chains_between(k, j, path + [k]))
        return res

    # Locate an interval with maximal chains of two different lengths.
    bad = None
    for i in range(m):
        for j in range(m):
            if i != j and le[i][j]:
                ch = chains_between(i, j, [i])
                lens = sorted(set(len(c) - 1 for c in ch))
                if len(lens) > 1:
                    bad = (i, j, ch, lens)
                    break
        if bad:
            break
    assert bad is not None, "network was expected to be a counterexample"

    i, j, ch, lens = bad
    print("NONGRADED_INTERVAL %s -> %s" % (setstr(seps[i]), setstr(seps[j])))
    ch_sorted = sorted(ch, key=lambda c: (len(c), [seps[x] for x in c]))
    for k, c in enumerate(ch_sorted, 1):
        print("INTERVAL_CHAIN_%d %s LENGTH=%d" % (
            k, " < ".join(setstr(seps[x]) for x in c), len(c) - 1))
    print("INTERVAL_CHAIN_LENGTHS=" + ",".join(str(x) for x in lens))

    # Also enumerate every maximal chain of the whole lattice (bottom -> top).
    # The bottom is the minimum region {s}; the top is R({t}) = V\{t}.
    bottom = next(i for i in range(m) if regions[seps[i]] == source_bit)
    top = next(i for i in range(m) if regions[seps[i]] == (allmask ^ sink_bit))
    full_chains = chains_between(bottom, top, [bottom])
    full_chains.sort(key=lambda c: (len(c), [seps[x] for x in c]))
    print("FULL_LATTICE_MAXIMAL_CHAINS=%d" % len(full_chains))
    for k, c in enumerate(full_chains, 1):
        print("FULL_CHAIN_%d %s LENGTH=%d" % (
            k, " < ".join(setstr(seps[x]) for x in c), len(c) - 1))

    assert lens == [2, 3]
    print("RESULT: NON_GRADED_COUNTEREXAMPLE_N8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
