"""Art.18.3 backend gate — the implementation the rulebook says does not exist.

Rulebook v0.3 Art.18.5: "the gate in 18.3 is specified and NOT implemented ...
a gate that cannot fail is a producer of false green."

This file implements it so that it CAN fail, and ships a poison test that
proves the failure path is live.

Gate: closure ACCEPTED iff n_required(row) <= n_supplied(backend), on every
relevant dimension. Compares two REGISTERED integers. Adjudicates qualification,
never truth.

Usage:
  python checker/backend_gate.py --rows rows --scope registry/backend-scope.json
  python checker/backend_gate.py --rows rows --scope ... --what-if
  python checker/backend_gate.py --rows rows --scope ... --poison

Exit codes: 0 all admissible, 1 at least one rejection, 2 poison CAUGHT (gate broken)
"""
import argparse, json, os, sys, glob

TOOLS = ['lean', 'gap', 'arend', 'rzk', 'coq', 'agda', 'sage', 'python']


def load_scope(path):
    t = json.load(open(path, encoding='utf-8'))
    out = {}
    for e in t['backends']:
        out[e['backend'].lower()] = e
    return out


def normalize(name):
    """'GAP 4' / 'Lean 4 (CIC)' / 'Sage/Pari' / 'python3' -> canonical key."""
    s = str(name).lower()
    for t in TOOLS:
        if t in s:
            return t
    return s.strip()


def infer_backend(row):
    bd = (row.get('proposition_registration') or {}).get('backend_declaration') or {}
    if bd.get('backend'):
        return normalize(bd['backend']), 'declared'
    env = str((row.get('budget') or {}).get('E') or '').lower()
    for t in TOOLS:
        if t in env:
            return t, 'inferred_from_env'
    return None, 'none'


def verdict(row, scope, what_if=False):
    prop = row.get('proposition_registration') or {}
    obj = row.get('object_registration') or {}
    bd = prop.get('backend_declaration') or {}
    # The gate is a MERGE-TIME gate: it evaluates a closure claim, not inventory.
    # A row with no backend declaration has not made a closure claim yet.
    if not bd:
        return ('NO_CLAIM', 'no backend_declaration: inventory row, gate not engaged', None, None)
    nreq = bd.get('n_required')
    if nreq is None:
        nreq = 0
    backend, how = infer_backend(row)
    if backend is None:
        return ('REJECT', 'DYN/no backend registered: Art.18.2 row suspends with debt visible', None, None)
    if backend not in scope:
        return ('REJECT', 'backend %r absent from scope table v0.1 (silent extension forbidden, 18.4)' % backend, nreq, None)
    entry = scope[backend]
    nsup = entry['n_supplied']
    status = entry.get('status', 'SUSPENDED')

    if what_if:
        # Correction hypothesis: finite-discrete combinatorial content is 0-path,
        # not 1-path. Art.18.1 says inflating n_required prices you out of cheap
        # backends; this applies that correction and reports the delta.
        cls = obj.get('class') or prop.get('settlement_certificate_class') or ''
        cls = {'Π': 'Pi', 'π': 'Pi', 'Σ': 'Sigma', 'σ': 'Sigma'}.get(cls, cls)
        if cls in ('Sigma', 'Pi', 'U', 'S', 'P', 'L0', 'L1', 'L2', 'L3'):
            nreq = 0

    if nreq <= nsup:
        return ('ACCEPT', 'n_required=%s <= n_supplied=%s (%s, %s)' % (nreq, nsup, backend, status), nreq, nsup)
    return ('REJECT', 'n_required=%s > n_supplied=%s (%s, %s): Art.18.3 rejects at merge' % (nreq, nsup, backend, status), nreq, nsup)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', default='rows')
    ap.add_argument('--scope', default='registry/backend-scope.json')
    ap.add_argument('--what-if', action='store_true')
    ap.add_argument('--poison', action='store_true')
    ap.add_argument('--expect', default=None,
                    help='snapshot JSON {"accept":N,"reject":N,"evaluated":N}; exit 1 on drift')
    ap.add_argument('--write-expect', default=None,
                    help='write the current distribution to this snapshot path and exit 0')
    a = ap.parse_args()

    scope = load_scope(a.scope)
    rows = []
    for p in sorted(glob.glob(os.path.join(a.rows, '*.json'))):
        try:
            rows.append(json.load(open(p, encoding='utf-8')))
        except Exception:
            continue

    if a.poison:
        fake = {'row_id': 'ROW-POISON-9999',
                'proposition_registration': {'backend_declaration': {'backend': 'python', 'n_required': 2, 'n_supplied': 0}}}
        v, why, nr, ns = verdict(fake, scope, what_if=False)
        print('POISON row n_required=2 vs python n_supplied=0 ->', v)
        if v == 'REJECT':
            print('POISON_TEST PASS (failure path is live)')
            return 1 if False else 0
        print('POISON_CAUGHT: gate accepted a case it must reject')
        return 2

    rejected = accepted = noclaim = 0
    for r in rows:
        v, why, nr, ns = verdict(r, scope, what_if=a.what_if)
        if v == 'REJECT':
            rejected += 1
            print('REJECT %-14s %s' % (r.get('row_id'), why))
        elif v == 'NO_CLAIM':
            noclaim += 1
        else:
            accepted += 1
    print('\nMODE=%s EVALUATED=%d ACCEPT=%d REJECT=%d NO_CLAIM=%d' % (
        'what-if' if a.what_if else 'baseline', accepted + rejected, accepted, rejected, noclaim))

    dist = {'accept': accepted, 'reject': rejected, 'evaluated': accepted + rejected}
    if a.write_expect:
        os.makedirs(os.path.dirname(a.write_expect) or '.', exist_ok=True)
        json.dump(dist, open(a.write_expect, 'w', encoding='utf-8'), indent=2)
        print('WROTE SNAPSHOT', a.write_expect, dist)
        return 0
    if a.expect:
        exp = json.load(open(a.expect, encoding='utf-8'))
        if dist != exp:
            print('DRIFT: expected %s got %s -- a row changed admissibility silently' % (exp, dist))
            return 1
        print('SNAPSHOT MATCH: %s' % dist)
        return 0
    return 0 if rejected == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
