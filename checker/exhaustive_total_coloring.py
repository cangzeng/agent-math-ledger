"""ROW-2026-0130 materialisation + 0-path exhaustive check.

Graph rebuilt from arXiv 2609.38417 §2 (quoted in the row):
  B1..B4 = four vertex-disjoint K_{2,3}; private vertices a_i,b_i;
  terminals v_{i,j} for j in {1,2,3,4}\\{i}; cross edge v_{i,j}--v_{j,i}.

Then: structural validation (simple, cubic, n=20) + total-colouring search at k=4.

Honest limits: this certifies a 0-path finite shell. It does NOT re-derive the
list assignment (chi''_ell=5) — that part needs the source's list map and is the
agent's job, not the builder's.
"""
import json, hashlib, sys, time

K = 4
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0


def build():
    V, E = [], []
    for i in range(1, 5):
        V += ['a%d' % i, 'b%d' % i]
        for j in range(1, 5):
            if j != i:
                V.append('v%d%d' % (i, j))
    for i in range(1, 5):
        for j in range(1, 5):
            if j != i:
                E.append(('a%d' % i, 'v%d%d' % (i, j)))
                E.append(('b%d' % i, 'v%d%d' % (i, j)))
    for i in range(1, 5):
        for j in range(i + 1, 5):
            E.append(('v%d%d' % (i, j), 'v%d%d' % (j, i)))
    return V, E


def validate(V, E):
    assert len(V) == 20, len(V)
    assert len(E) == 30, len(E)
    assert len(set(map(tuple, E))) == len(E), 'duplicate edge'
    deg = {v: 0 for v in V}
    for u, w in E:
        assert u != w
        deg[u] += 1; deg[w] += 1
    assert set(deg.values()) == {3}, sorted(set(deg.values()))
    return deg


def solve(V, E):
    """Total colouring as 4-colouring of the total graph, DSATUR + forward check."""
    objs = ['V:' + v for v in V] + ['E:%s-%s' % e for e in E]
    conf = {o: set() for o in objs}
    adj = {v: set() for v in V}
    for u, w in E:
        adj[u].add(w); adj[w].add(u)
    for v in V:
        conf['V:' + v] |= {'V:' + u for u in adj[v]}
    for i, (u, w) in enumerate(E):
        key = 'E:%s-%s' % (u, w)
        conf[key] |= {'V:' + u, 'V:' + w}
        for j, (x, y) in enumerate(E):
            if i != j and ({x, y} & {u, w}):
                conf[key].add('E:%s-%s' % (x, y))
    for v in V:
        for i, (u, w) in enumerate(E):
            if v in (u, w):
                conf['V:' + v].add('E:%s-%s' % (u, w))

    colors = {}
    stats = {'nodes': 0, 't0': time.time()}

    # symmetry precolour: pin only a1=0; pinning more blocks kills feasible solutions
    # (see design_note in ROW-2026-0130: four-pin version exhausts at 511 nodes)
    pre = {'V:a1': 0}

    def consistent(o, c):
        return all(colors.get(n) != c for n in conf[o])

    def dsatur():
        best, bestkey = None, None
        for o in objs:
            if o in colors:
                continue
            sat = len({colors[n] for n in conf[o] if n in colors})
            key = (sat, len(conf[o]))
            if bestkey is None or key > bestkey:
                best, bestkey = o, key
        return best

    def dfs(done):
        stats['nodes'] += 1
        if stats['nodes'] % 20000 == 0 and time.time() - stats['t0'] > LIMIT:
            raise TimeoutError
        if done == len(objs):
            return True
        o = dsatur()
        # try the colour least used by neighbours first
        used = {}
        for n in conf[o]:
            if n in colors:
                used[colors[n]] = used.get(colors[n], 0) + 1
        for c in sorted(range(K), key=lambda c: used.get(c, 0)):
            if consistent(o, c):
                colors[o] = c
                if dfs(done + 1):
                    return True
                del colors[o]
        return False

    for o, c in pre.items():
        if not consistent(o, c):
            return None, stats
        colors[o] = c
    found = False
    try:
        found = dfs(len(colors))
    except TimeoutError:
        found = False
    return (colors if found else None), stats


if __name__ == '__main__':
    V, E = build()
    deg = validate(V, E)
    print('STRUCT PASS: |V|=20 |E|=30 simple cubic, all deg=3')
    t0 = time.time()
    cols, st = solve(V, E)
    dt = time.time() - t0
    if cols is None:
        print('NO 4-TOTAL-COLOURING found within %.1fs (nodes=%d)' % (dt, st['nodes']))
        sys.exit(1)
    # canonical witness
    w = {
        'vertex_colors': {v: cols['V:' + v] for v in V},
        'edge_colors': {'%s-%s' % e: cols['E:%s-%s' % e] for e in E},
    }
    blob = json.dumps(w, sort_keys=True, separators=(',', ':')).encode()
    sha = hashlib.sha256(blob).hexdigest()
    # verify witness independently
    for u, w2 in E:
        assert w['vertex_colors'][u] != w['vertex_colors'][w2], 'edge endpoints clash'
        assert w['edge_colors']['%s-%s' % (u, w2)] != w['vertex_colors'][u]
        assert w['edge_colors']['%s-%s' % (u, w2)] != w['vertex_colors'][w2]
    for i, (u, w2) in enumerate(E):
        for j, (x, y) in enumerate(E):
            if i < j and ({x, y} & {u, w2}):
                assert w['edge_colors']['%s-%s' % (u, w2)] != w['edge_colors']['%s-%s' % (x, y)]
    print('WITNESS PASS: 4-total-colouring verified independent of the search')
    print('nodes=%d seconds=%.2f' % (st['nodes'], dt))
    print('witness_sha256=%s' % sha)
    out = {'row_id': 'ROW-2026-0130', 'k': K, '|V|': len(V), '|E|': len(E),
           'witness': w, 'witness_sha256': sha, 'search_nodes': st['nodes'],
           'refutation_shape': 'any 4-total-colouring witness for this graph, or a graph that is not cubic on 20 vertices'}
    open('data/ROW-2026-0130-witness.json', 'w', encoding='utf-8').write(
        json.dumps(out, indent=2, ensure_ascii=False))
    print('WROTE data/ROW-2026-0130-witness.json')
