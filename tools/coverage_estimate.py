#!/usr/bin/env python3
"""coverage_estimate.py -- deterministic coverage estimate for Costas checkpoints.

The denominator is an exact, reproducible upper bound, not an external guess:
for a shard of size |V0|, the *unpruned* permutation tree (fixing f(0), then
choosing the remaining values without the Costas vector constraint) has

    |V0| * sum_{k=1}^{n-2} P(n-1, k)

nodes at partial lengths 2..n-1. The harness's `nodes` field counts the same
depth range after the Costas pruning, so

    coverage = nodes / unpruned_tree_nodes

is a monotone, reproducible fraction of the shard's unpruned tree. It is a
coverage proxy (pruned-tree coverage can be higher), never a probability.

For n=32, --shards 8 and --shards 32 both normalize to the official 8-shard
partition S00..S07: a microshard with index v belongs to official shard v % 8.
This prevents renaming or splitting a shard to reset pricing or inflate a
denominator.

Schema: aml-coverage-estimate/v1
"""
import argparse
import hashlib
import json
import math
import os
import sys

SCHEMA = 'aml-coverage-estimate/v1'
ESTIMATOR = 'unpruned-permutation-tree-nodes-v1'
BASIS = ('nodes / (|V0_official| * sum_{k=1}^{n-2} P(n-1,k)); '
         'cumulative from start; unpruned permutation-tree upper bound')
OFFICIAL_N = 32
OFFICIAL_SHARDS = 8
SUPPORTED_SHARDS = (8, 32)


def estimator_sha256():
    with open(os.path.abspath(__file__), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def canonical_shard(n, shard, shards):
    """Return (official_shard, official_shards) used for pricing and coverage."""
    if not (0 <= shard < shards):
        raise ValueError('require 0 <= shard < shards, got shard=%r shards=%r' % (shard, shards))
    if n == OFFICIAL_N:
        if shards not in SUPPORTED_SHARDS:
            raise ValueError('n=32 supports --shards 8 or 32 for priced checkpoints, got %r' % shards)
        return shard % OFFICIAL_SHARDS, OFFICIAL_SHARDS
    return shard, shards


def denominator_nodes(n, official_shard, official_shards):
    if n < 2:
        raise ValueError('n must be >= 2')
    v0 = [v for v in range(n) if v % official_shards == official_shard]
    if not v0:
        raise ValueError('empty official shard for n=%d shards=%d shard=%d'
                         % (n, official_shards, official_shard))
    # Partial lengths 2..n-1 correspond to k=1..n-2 chosen values after v0.
    return len(v0) * sum(math.perm(n - 1, k) for k in range(1, n - 1))


def estimate(n, shard, shards, nodes, status='budget_exhausted'):
    if not isinstance(nodes, int) or isinstance(nodes, bool) or nodes < 0:
        raise ValueError('nodes must be a non-negative int')
    cs, csh = canonical_shard(n, shard, shards)
    den = denominator_nodes(n, cs, csh)
    if den <= 0:
        raise ValueError('denominator is zero')
    terminal = status in ('hit', 'exhausted')
    if terminal:
        ratio_sci = '1.00e+00'
        log10_cov = 0.0
    else:
        if nodes <= 0:
            raise ValueError('budget_exhausted checkpoint needs positive nodes')
        ratio = nodes / den
        ratio_sci = '%.2e' % ratio
        log10_cov = round(math.log10(nodes) - math.log10(den), 3)
    return {
        'schema': SCHEMA,
        'estimator': ESTIMATOR,
        'estimator_sha256': estimator_sha256(),
        'n': n,
        'shard': shard,
        'shards': shards,
        'official_shard': 'S%02d' % cs,
        'official_shards': csh,
        'numerator_nodes': nodes,
        'denominator_nodes': str(den),
        'coverage_ratio_sci': ratio_sci,
        'coverage_log10': log10_cov,
        'basis': BASIS,
        'terminal': terminal,
    }


def compare(declared, computed):
    """Return list of mismatched required fields. Extra fields are allowed only if equal."""
    required = ('schema', 'estimator', 'estimator_sha256', 'n', 'shard', 'shards',
                'official_shard', 'official_shards', 'numerator_nodes',
                'denominator_nodes', 'coverage_ratio_sci', 'coverage_log10',
                'basis', 'terminal')
    errs = []
    if not isinstance(declared, dict):
        return ['coverage_estimate must be a JSON object']
    for key in required:
        if key not in declared:
            errs.append('coverage_estimate missing %s' % key)
        elif declared.get(key) != computed.get(key):
            errs.append('coverage_estimate.%s=%r != recomputed %r'
                        % (key, declared.get(key), computed.get(key)))
    extra = sorted(set(declared) - set(required))
    if extra:
        errs.append('coverage_estimate has unexpected field(s): %s' % ', '.join(extra))
    return errs


def selftest():
    ok = True
    e = estimate(32, 7, 8, 71823877)
    checks = [
        ('S07 denominator is exact', e['denominator_nodes'] == '56516616951298223847284660182018924'),
        ('S07 coverage log10', e['coverage_log10'] == -26.896),
        ('S07 coverage sci', e['coverage_ratio_sci'] == '1.27e-27'),
        ('S07 official shard', e['official_shard'] == 'S07'),
    ]
    # Microshard v=7 (shards=32) shares the same official S07 denominator.
    micro = estimate(32, 7, 32, 71823877)
    checks.append(('microshard normalizes to S07', micro['official_shard'] == 'S07' and
                   micro['denominator_nodes'] == e['denominator_nodes']))
    # Shard 15 also belongs to official S07.
    micro15 = estimate(32, 15, 32, 123)
    checks.append(('microshard 15 normalizes to S07', micro15['official_shard'] == 'S07'))
    ex = estimate(32, 0, 8, 1, status='exhausted')
    checks.append(('exhausted is terminal full coverage',
                   ex['terminal'] is True and ex['coverage_log10'] == 0.0 and
                   ex['coverage_ratio_sci'] == '1.00e+00'))
    checks.append(('missing field refused', compare({}, e) != []))
    checks.append(('wrong log10 refused', compare(dict(e, coverage_log10=-20.0), e) != []))
    try:
        estimate(32, 7, 16, 10)
        checks.append(('unsupported shard count refused', False))
    except ValueError:
        checks.append(('unsupported shard count refused', True))
    for label, passed in checks:
        ok = ok and passed
        print('%s  %s' % ('PASS' if passed else 'FAIL', label))
    print('COVERAGE-SELFTEST', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=32)
    ap.add_argument('--shard', type=int)
    ap.add_argument('--shards', type=int, default=8)
    ap.add_argument('--nodes', type=int)
    ap.add_argument('--status', default='budget_exhausted')
    ap.add_argument('--stdout-json', help='path to the deterministic stdout JSON')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.stdout_json:
        with open(a.stdout_json, encoding='utf-8') as f:
            doc = json.load(f)
        a.n = int(doc.get('n', a.n))
        a.shard = int(doc.get('shard', a.shard))
        a.shards = int(doc.get('shards', a.shards))
        a.nodes = int(doc.get('nodes', a.nodes if a.nodes is not None else 0))
        a.status = str(doc.get('status', a.status))
    if a.shard is None or a.nodes is None:
        ap.error('--shard and --nodes are required unless --stdout-json is given')
    out = estimate(a.n, a.shard, a.shards, a.nodes, a.status)
    sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())