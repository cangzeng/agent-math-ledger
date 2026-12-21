#!/usr/bin/env python3
"""costas_search.py -- deterministic bounded backtracking harness for Costas arrays.

Pinned harness for the collaboration-lane pilot ROW-2026-0304
(theorem costas_array_32 : ∃ f : Equiv.Perm (Fin 32), IsCostas f).

A Costas permutation f of {0,...,n-1} has all displacement vectors
(j-i, f(j)-f(i)) (i<j) pairwise distinct.

Shards are disjoint by the first value f(0): shard s of S covers
    v0 in {s, s+S, s+2S, ...} intersect {0,...,n-1}.
Output is deterministic JSON (no timestamps), so stdout sha256 is the
checkpoint hash. A bounded run that finds nothing is still a receipt:
status is "budget_exhausted" (checkpoint) or "exhausted" (done-finding-nothing).
"""
import argparse
import hashlib
import json
import sys


def is_costas(p):
    n = len(p)
    if sorted(p) != list(range(n)):
        return False
    seen = set()
    for i in range(n):
        for j in range(i + 1, n):
            d = (j - i, p[j] - p[i])
            if d in seen:
                return False
            seen.add(d)
    return True


def canonical_sha(obj):
    s = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


class _Budget(Exception):
    pass


def search(n, shard, shards, max_steps):
    if not (0 <= shard < shards):
        raise ValueError('require 0 <= shard < shards')
    v0_all = [v for v in range(n) if v % shards == shard]
    steps = 0
    nodes = 0
    exhausted_v0 = []
    current_v0 = None
    perm = []
    used = set()
    vectors = set()
    result = {'status': 'exhausted', 'candidate': None}
    sys.setrecursionlimit(max(1000, n * 20 + 200))

    def dfs():
        nonlocal steps, nodes
        if len(perm) == n:
            if is_costas(perm):
                result['status'] = 'hit'
                result['candidate'] = perm[:]
                return True
            return False
        r = len(perm)
        for v in range(n):
            if v in used:
                continue
            new_vecs = []
            ok = True
            for i, pv in enumerate(perm):
                vec = (r - i, v - pv)
                if vec in vectors:
                    ok = False
                    break
                new_vecs.append(vec)
            steps += 1
            if steps > max_steps:
                raise _Budget()
            if not ok:
                continue
            perm.append(v); used.add(v)
            for vec in new_vecs:
                vectors.add(vec)
            nodes += 1
            if dfs():
                return True
            # undo
            for vec in new_vecs:
                vectors.discard(vec)
            used.discard(v)
            perm.pop()
        return False

    try:
        for v0 in v0_all:
            current_v0 = v0
            perm = [v0]; used = {v0}; vectors = set()
            if dfs():
                if result['status'] == 'hit':
                    break
            perm = []; used = set(); vectors = set()
            exhausted_v0.append(v0)
    except _Budget:
        frontier = {
            'n': n, 'shard': shard, 'shards': shards,
            'current_first_value': current_v0,
            'stack_perm': perm[:], 'stack_used': sorted(used),
            'stack_vectors': sorted([list(x) for x in vectors]),
            'steps': steps,
        }
        return {
            'n': n, 'shard': shard, 'shards': shards, 'status': 'budget_exhausted',
            'steps': steps, 'nodes': nodes,
            'exhausted_first_values': exhausted_v0, 'current_first_value': current_v0,
            'frontier_hash': canonical_sha(frontier), 'candidate': None,
        }
    if result['status'] == 'hit':
        return {
            'n': n, 'shard': shard, 'shards': shards, 'status': 'hit',
            'steps': steps, 'nodes': nodes,
            'exhausted_first_values': exhausted_v0, 'current_first_value': current_v0,
            'frontier_hash': canonical_sha({'n': n, 'shard': shard, 'candidate': result['candidate']}),
            'candidate': result['candidate'],
        }
    return {
        'n': n, 'shard': shard, 'shards': shards, 'status': 'exhausted',
        'steps': steps, 'nodes': nodes, 'exhausted_first_values': exhausted_v0,
        'current_first_value': current_v0,
        'frontier_hash': canonical_sha({'n': n, 'shard': shard, 'exhausted': exhausted_v0}),
        'candidate': None,
    }


def selftest():
    ok = True
    for n in (2, 3, 4, 5):
        r = search(n, 0, 1, 2_000_000)
        good = r['status'] == 'hit' and is_costas(r['candidate'])
        ok = ok and good
        print('%s  n=%d status=%s candidate=%s' % ('PASS' if good else 'FAIL', n, r['status'], r.get('candidate')))
    if is_costas([0, 0, 1, 2]):
        print('FAIL  duplicate permutation accepted'); ok = False
    else:
        print('PASS  duplicate permutation rejected')
    r1 = search(32, 0, 8, 50)
    r2 = search(32, 0, 8, 50)
    det = r1 == r2 and r1['status'] == 'budget_exhausted' and len(r1['frontier_hash']) == 64
    ok = ok and det
    print('%s  deterministic budget checkpoint status=%s hash=%s' % ('PASS' if det else 'FAIL', r1['status'], r1['frontier_hash'][:16]))
    print('SELFTEST', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=32)
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=8)
    ap.add_argument('--max-steps', type=int, default=100000)
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    out = search(a.n, a.shard, a.shards, a.max_steps)
    sys.stdout.buffer.write((json.dumps(out, sort_keys=True, separators=(',', ':'), ensure_ascii=False) + '\n').encode('utf-8'))
    return 0


if __name__ == '__main__':
    sys.exit(main())