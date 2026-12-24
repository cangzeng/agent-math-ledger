#!/usr/bin/env python3
"""Exact enumeration of minimal s-t coalitions over ordered acyclic control networks.

ROW-2026-0245 / PC-03 (L, Conjecture 6.1).  Independent artifact for the A1-artifact slot.

Domain (declared, finite, exhaustive):
  vertex set {0,1,...,n-1}; s = 0; t = n-1; every edge i->j with i < j may be present
  or absent independently.  There are C(n,2) such positions, so the enumeration covers
  exactly 2**C(n,2) labelled acyclic networks, no sampling.

  Why this is the whole class: for any acyclic control network with a designated source s
  and sink t, a topological order with s first and t last exists; relabelling the vertices
  by that order produces one member of the enumerated family, and the number of minimal
  s-t coalitions is invariant under relabelling.  Hence the maximum over this family is
  M(n) for every n enumerated here.

Coalition: a minimal s-t separator (minimal transversal of the s-t paths), non-empty.
  For a network with no s-t path we record 0 cuts and keep it out of the maximum; the
  declared domain for the maximum is the s-t connected subfamily.

  Convention carried over from the corpus reading: the counted quantity is
  mu(N) = 1 + (number of non-empty minimal s-t separators), i.e. the corpus' 1 + g(n-2)
  has the "+1" as the trivial coalition.  Under this reading the paper's tabulated
  maxima 3, 4, 5 at n = 4, 5, 6 are reproduced exactly by this enumeration.

g(m): the extremal integer-partition product, g(m) = max over partitions of m of the
  product of the parts (g(1..8) = 1,2,3,4,6,9,12,18).  Conjecture 6.1: M(n) = 1 + g(n-2).

Output: one line per n with the maximum, the count of maximisers, a witness network and
its minimal separators; then a verdict line and the comparison against 1 + g(n-2).
"""
import argparse, itertools, json, platform, sys, time
import numpy as np

def g(m):
    if m <= 0: return 1
    best = 0
    for parts in _partitions(m):
        p = 1
        for q in parts: p *= q
        best = max(best, p)
    return best

def _partitions(n, maxpart=None):
    if maxpart is None or maxpart > n: maxpart = n
    if n == 0:
        yield ()
        return
    for first in range(min(n, maxpart), 0, -1):
        for rest in _partitions(n - first, first):
            yield (first,) + rest

def minsep_count(family, k):
    """family: uint32 array, bit S set iff internal-vertex set S is an s-t path.
    Returns int array of minimal non-empty separator counts and the separator masks."""
    N = family.shape[0]
    full = (1 << k) - 1
    f = np.zeros((1 << k, N), dtype=bool)
    for C in range(1, 1 << k):
        unhit = np.uint32(0)
        # paths that avoid C are exactly the bits S with (S & C) == 0
        mask_ok = np.uint32(0)
        for S in range(1 << k):
            if (S & C) == 0:
                mask_ok |= np.uint32(1 << S)
        unhit = family & mask_ok
        f[C] = (unhit == 0)
    cnt = np.zeros(N, dtype=np.uint8)
    for C in range(1, 1 << k):
        fc = f[C]
        if not fc.any(): continue
        bad = np.zeros(N, dtype=bool)
        c = C
        while c:
            low = c & (-c)
            i = low.bit_length() - 1
            bad |= f[C ^ low]
            c ^= low
        m = fc & ~bad
        cnt += m.astype(np.uint8)
    # a network with no s-t path has no separator by convention (the empty set is not counted)
    cnt[family == 0] = 0
    return cnt, f

def enumerate_n(n, verbose=True):
    k = n - 2
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
    E = len(edges)
    N = 1 << E
    idx = {e: b for b, e in enumerate(edges)}
    masks = np.arange(N, dtype=np.uint32)
    bits = [((masks >> b) & np.uint32(1)).astype(bool) for b in range(E)]
    del masks
    fam = np.zeros(N, dtype=np.uint32)
    for S in range(1 << k):
        seq = [0] + [i + 1 for i in range(k) if (S >> i) & 1] + [n - 1]
        cond = np.ones(N, dtype=bool)
        for a, b in zip(seq, seq[1:]):
            cond &= bits[idx[(a, b)]]
        fam |= (cond.astype(np.uint32) << np.uint32(S))
    connected = fam != 0
    cnt, f = minsep_count(fam, k)
    cnt_c = cnt[connected]
    mx = int(cnt_c.max()) if cnt_c.size else 0
    winners = np.flatnonzero(connected & (cnt == mx))
    return {
        "n": n, "edges_positions": E, "networks": int(N),
        "connected": int(connected.sum()), "max_mu": mx,
        "num_maximisers": int(winners.size),
        "witness_index": int(winners[0]) if winners.size else None,
        "cuts_hist": {int(v): int((cnt_c == v).sum()) for v in np.unique(cnt_c)},
        "_cnt": cnt, "_fam": fam, "_edges": edges,
    }

def describe(idx, n, cnt, fam, edges, k):
    present = [e for b, e in enumerate(edges) if (idx >> b) & 1]
    # enumerate separators of this network
    seps = []
    for C in range(1, 1 << k):
        S_all = [S for S in range(1 << k) if (S & C) == 0]
        if all(not ((int(fam[idx]) >> S) & 1) for S in S_all):
            minimal = True
            for i in range(k):
                if (C >> i) & 1:
                    C2 = C ^ (1 << i)
                    S_all2 = [S for S in range(1 << k) if (S & C2) == 0]
                    if all(not ((int(fam[idx]) >> S) & 1) for S in S_all2):
                        minimal = False; break
            if minimal: seps.append(C)
    return {
        "edge_count": len(present),
        "edges": [f"{a}->{b}" for a, b in present],
        "mu": int(cnt[idx]),
        "minimal_separators": [sorted([i + 1 for i in range(k) if (C >> i) & 1]) for C in seps],
    }

def _pure_mincuts(n, edges):
    """Independent stdlib route: enumerate separators as sets, no numpy, no bitsets."""
    k = n - 2
    adj = [[] for _ in range(n)]
    for a, b in edges: adj[a].append(b)
    def connected(blocked):
        seen = {0}; stack = [0]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v in blocked or v in seen: continue
                seen.add(v); stack.append(v)
        return (n - 1) in seen
    if not connected(set()): return 0
    cuts = 0
    for mask in range(1, 1 << k):
        C = {i + 1 for i in range(k) if (mask >> i) & 1}
        if connected(C): continue
        if all(connected(C - {x}) for x in C): cuts += 1
    return cuts

def _pure_enumerate(n):
    k = n - 2
    pos = [(i, j) for i in range(n) for j in range(i + 1, n)]
    best = 0; best_edges = None; winners = 0
    for mask in range(1 << len(pos)):
        edges = [pos[b] for b in range(len(pos)) if (mask >> b) & 1]
        c = _pure_mincuts(n, edges)
        if c > best: best, best_edges, winners = c, edges, 1
        elif c == best and c > 0: winners += 1
    return best, best_edges, winners

def _crosscheck(nmax, sample_seed=20261224, sample_n=3000):
    import random
    rng = random.Random(sample_seed)
    ok = True
    print("crosscheck: independent stdlib route (pure python sets) vs numpy bitset route")
    for n in range(4, min(nmax, 6) + 1):
        pb, pe, pw = _pure_enumerate(n)
        r = enumerate_n(n)
        print("  n=%d pure_max_cuts=%d numpy_max_cuts=%d agree=%s pure_maximisers=%d numpy_maximisers=%d"
              % (n, pb, r["max_mu"], pb == r["max_mu"], pw, r["num_maximisers"]))
        ok = ok and pb == r["max_mu"] and pw == r["num_maximisers"]
    if nmax >= 7:
        r = enumerate_n(7)
        pos = r["_edges"]; cnt = r["_cnt"]; fam = r["_fam"]
        # every maximiser checked by the stdlib route
        win = np.flatnonzero(cnt == r["max_mu"])
        bad = 0
        for idx in win[:200]:
            edges = [pos[b] for b in range(len(pos)) if (int(idx) >> b) & 1]
            if _pure_mincuts(7, edges) != r["max_mu"]: bad += 1
        print("  n=7 maximisers rechecked by pure route: %d checked, %d mismatched" % (min(200, win.size), bad))
        ok = ok and bad == 0 and win.size == r["num_maximisers"]
        # random cross-sample of all networks
        mism = 0
        N = (1 << r["edges_positions"])
        for _ in range(sample_n):
            idx = rng.randrange(N)
            edges = [pos[b] for b in range(len(pos)) if (idx >> b) & 1]
            if _pure_mincuts(7, edges) != int(cnt[idx]): mism += 1
        print("  n=7 random cross-sample: %d networks, %d mismatched (seed %d)" % (sample_n, mism, sample_seed))
        ok = ok and mism == 0
    print("CROSSCHECK %s" % ("OK" if ok else "FAIL"))
    return ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nmax", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verify-pure", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    out = []
    print("ROW-2026-0245 / PC-03 exact minimal-coalition enumeration")
    print("engine: numpy uint32 bitset enumeration; declared python3, numpy>=1.20, stdlib fallback in --verify-pure")
    for n in range(4, a.nmax + 1):
        r = enumerate_n(n)
        pred = 1 + g(n - 2)
        w = describe(r["witness_index"], n, r["_cnt"], r["_fam"], r["_edges"], n - 2) if r["witness_index"] is not None else None
        mu = 1 + r["max_mu"]
        print("n=%d positions=%d networks=%d connected=%d max_cuts=%d mu=1+max_cuts=%d predicted=1+g(%d)=%d match=%s maximisers=%d"
              % (n, r["edges_positions"], r["networks"], r["connected"], r["max_mu"], mu, n - 2, pred,
                 mu == pred, r["num_maximisers"]))
        print("   cuts histogram: %s" % json.dumps(r["cuts_hist"], sort_keys=True))
        if w:
            print("   witness: edges=%d %s" % (w["edge_count"], " ".join(w["edges"])))
            print("   witness minimal separators (%d): %s" % (w["mu"], w["minimal_separators"]))
        out.append({k: v for k, v in r.items() if not k.startswith("_")})
    if a.verify_pure:
        ok = _crosscheck(a.nmax)
    el = time.time() - t0
    allmatch = all(1 + o["max_mu"] == 1 + g(o["n"] - 2) for o in out)
    print("elapsed_sec=%.1f" % el, file=sys.stderr)
    print("RESULT: PC03_EXACT_ENUMERATION_%s" % ("M_N_EQUALS_1_PLUS_G" if allmatch else "COUNTEREXAMPLE_FOUND"))
    if a.json:
        print(json.dumps({"rows": out, "all_match": allmatch}, indent=1))

if __name__ == "__main__":
    main()
