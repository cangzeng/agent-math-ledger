#!/usr/bin/env python3
"""gate_correlation_audit.py -- declared correlation matrix and effective gate count.

This tool reports a *declared* subset of gate checks, not a count of every
named workflow step.  All inputs, rho assumptions, q/v statuses, and the
sensitivity band are printed together; no single scalar is emitted alone.

Formula (Kish design effect for equal weights):
  rho_bar = mean off-diagonal pairwise correlation in the declared matrix
  n_eff   = n / (1 + (n - 1) * rho_bar)
For a single exchangeable block, n_eff = n / (1 + (n - 1) * rho) and the
hard upper bound is 1/rho.

q (false-accept rate) and v (false-reject rate) stay UNMEASURED until labeled
poison counts exist; UNMEASURED is not coerced to zero.

Usage:
  python tools/gate_correlation_audit.py --root . --write
  python tools/gate_correlation_audit.py --root . --check
  python tools/gate_correlation_audit.py --selftest
  python tools/gate_correlation_audit.py --root . --poison
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys

DECL_REL = 'data/gate-correlation.json'
REPORT_REL = 'data/gate-reliability.json'
WORKFLOW_REL = '.github/workflows/backend-gate.yml'
STEP_RE = re.compile(r'^      - name:\s*(.+)$', re.M)


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def workflow_named_steps(root):
    p = os.path.join(root, WORKFLOW_REL)
    text = open(p, encoding='utf-8').read()
    names = [m.group(1).strip() for m in STEP_RE.finditer(text)]
    return len(names), hashlib.sha256(text.encode('utf-8')).hexdigest()


def validate_declaration(decl):
    errs = []
    if not isinstance(decl, dict):
        return ['declaration must be a JSON object']
    if decl.get('schema') != 'aml-gate-correlation/v1':
        errs.append('schema must be aml-gate-correlation/v1')
    scope = decl.get('scope')
    if not isinstance(scope, dict):
        errs.append('scope must be an object')
    else:
        if scope.get('kind') != 'declared_subset':
            errs.append('scope.kind must be declared_subset')
        note = scope.get('scope_note')
        if not isinstance(note, str) or not note.strip():
            errs.append('scope.scope_note must declare the subset scope')
        elif 'not the full workflow-step count' not in note:
            errs.append('scope.scope_note must explicitly say it is not the full workflow-step count')
    families = decl.get('families')
    if not isinstance(families, dict) or not families:
        errs.append('families must be a non-empty object')
        families = {}
    for fid, fam in families.items():
        if not isinstance(fam, dict):
            errs.append('family %s must be an object' % fid)
            continue
        rho = fam.get('rho_declared')
        if isinstance(rho, bool) or not isinstance(rho, (int, float)) or not (0.0 <= rho < 1.0):
            errs.append('family %s rho_declared must be in [0,1)' % fid)
        if fam.get('rho_source') != 'declared':
            errs.append('family %s rho_source must be declared (not measured)' % fid)
        if not isinstance(fam.get('rationale'), str) or not fam['rationale'].strip():
            errs.append('family %s needs a rationale' % fid)
    checks = decl.get('checks')
    if not isinstance(checks, list) or not checks:
        errs.append('checks must be a non-empty list')
        checks = []
    nominal = scope.get('nominal_n') if isinstance(scope, dict) else None
    if nominal != len(checks):
        errs.append('scope.nominal_n %r != len(checks) %d' % (nominal, len(checks)))
    seen = set()
    for i, c in enumerate(checks):
        if not isinstance(c, dict):
            errs.append('checks[%d] must be an object' % i)
            continue
        cid = c.get('id')
        if not isinstance(cid, str) or not cid.strip():
            errs.append('checks[%d].id missing' % i)
            continue
        if cid in seen:
            errs.append('duplicate check id %s' % cid)
        seen.add(cid)
        if not isinstance(c.get('tool'), str) or not c['tool'].strip():
            errs.append('check %s missing tool' % cid)
        fam = c.get('family')
        if fam != 'independent' and fam not in families:
            errs.append('check %s has unknown family %r' % (cid, fam))
    return errs


def matrix_for(decl, rho_override=None):
    checks = decl['checks']
    n = len(checks)
    fams = decl['families']
    mat = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                mat[i][j] = 1.0
                continue
            fi, fj = checks[i].get('family'), checks[j].get('family')
            if fi == fj and fi != 'independent':
                rho = fams[fi]['rho_declared']
                if rho_override and fi in rho_override:
                    rho = rho_override[fi]
                mat[i][j] = float(rho)
    return mat


def n_eff_from_matrix(mat):
    n = len(mat)
    if n <= 1:
        return float(n), 0.0
    off = sum(mat[i][j] for i in range(n) for j in range(n) if i != j)
    rho_bar = off / (n * (n - 1))
    return n / (1.0 + (n - 1.0) * rho_bar), rho_bar


def compute_report(root, decl):
    errs = validate_declaration(decl)
    if errs:
        raise ValueError('; '.join(errs))
    mat = matrix_for(decl)
    n_eff, rho_bar = n_eff_from_matrix(mat)
    n = len(decl['checks'])
    wf_count, wf_sha = workflow_named_steps(root)
    src_p = os.path.join(root, DECL_REL)
    src_sha = hashlib.sha256(open(src_p, 'rb').read()).hexdigest()
    delta = 0.1
    fams = decl['families']
    low_rho_over = {f: max(0.0, float(v['rho_declared']) - delta) for f, v in fams.items()}
    high_rho_over = {f: min(0.99, float(v['rho_declared']) + delta) for f, v in fams.items()}
    n_eff_at_low_rho, _ = n_eff_from_matrix(matrix_for(decl, low_rho_over))
    n_eff_at_high_rho, _ = n_eff_from_matrix(matrix_for(decl, high_rho_over))
    n_eff_min = min(n_eff_at_low_rho, n_eff_at_high_rho)
    n_eff_max = max(n_eff_at_low_rho, n_eff_at_high_rho)
    qv = {}
    for c in decl['checks']:
        qv[c['id']] = {'q': c.get('q', 'UNMEASURED'), 'v': c.get('v', 'UNMEASURED')}
    report = {
        'schema': 'aml-gate-reliability/v1',
        'as_of': decl.get('as_of'),
        'source': DECL_REL,
        'source_sha256': src_sha,
        'workflow_path': WORKFLOW_REL,
        'workflow_named_steps_total': wf_count,
        'workflow_sha256': wf_sha,
        'nominal_scope': decl['scope']['kind'],
        'scope_note': decl['scope']['scope_note'],
        'nominal_n': n,
        'families': {
            f: {
                'rho_declared': v['rho_declared'],
                'rho_source': v['rho_source'],
                'hard_upper': 1.0 / float(v['rho_declared']) if float(v['rho_declared']) > 0 else None,
                'members': [c['id'] for c in decl['checks'] if c.get('family') == f],
            } for f, v in fams.items()
        },
        'rho_bar': round(rho_bar, 12),
        'n_eff': round(n_eff, 6),
        'inflation_factor': round(n / n_eff, 6) if n_eff else None,
        'sensitivity': {
            'rho_delta': delta,
            'n_eff_min': round(n_eff_min, 6),
            'n_eff_max': round(n_eff_max, 6),
            'span': round(abs(n_eff_max - n_eff_min), 6),
        },
        'q': 'UNMEASURED',
        'v': 'UNMEASURED',
        'q_v_note': 'q and v are UNMEASURED until labeled poison counts are supplied; UNMEASURED is never coerced to zero.',
        'checks': [
            {
                'id': c['id'],
                'tool': c['tool'],
                'family': c['family'],
                'rho_declared': 0.0 if c['family'] == 'independent' else fams[c['family']]['rho_declared'],
                'rho_source': 'independent' if c['family'] == 'independent' else 'declared',
                'q': qv[c['id']]['q'],
                'v': qv[c['id']]['v'],
            } for c in decl['checks']
        ],
    }
    return report


def header_lines(rep):
    sens = rep['sensitivity']
    return [
        'GATE-RELIABILITY scope=declared_subset n=%d workflow_named_steps=%d (not the same count)'
        % (rep['nominal_n'], rep['workflow_named_steps_total']),
        'GATE-RELIABILITY rho_source=declared q=%s v=%s rho_bar=%.6f n_eff=%.4f inflation=%.3fx'
        % (rep['q'], rep['v'], rep['rho_bar'], rep['n_eff'], rep['inflation_factor']),
        'GATE-RELIABILITY sensitivity rho_delta=%.1f n_eff_range=[%.4f, %.4f] span=%.4f'
        % (sens['rho_delta'], sens['n_eff_min'], sens['n_eff_max'], sens['span']),
    ]


def cmd_write(root):
    decl = load_json(os.path.join(root, DECL_REL))
    rep = compute_report(root, decl)
    out = os.path.join(root, REPORT_REL)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('\n'.join(header_lines(rep)))
    print('WROTE %s' % REPORT_REL)
    return 0


def cmd_check(root):
    decl = load_json(os.path.join(root, DECL_REL))
    rep = compute_report(root, decl)
    stored = load_json(os.path.join(root, REPORT_REL))
    if stored != rep:
        print('FAIL: %s does not match recomputation from %s' % (REPORT_REL, DECL_REL))
        return 1
    print('\n'.join(header_lines(rep)))
    print('GATE-RELIABILITY OK')
    return 0


def selftest():
    cases = []

    def ck(name, cond):
        cases.append((name, bool(cond)))

    def single(n, rho):
        return n / (1.0 + (n - 1.0) * rho)

    ck('formula 1000 rho=0.01 -> 90.99', abs(single(1000, 0.01) - 90.99181073703367) < 1e-9)
    ck('formula 1000 rho=0.05 -> 19.63', abs(single(1000, 0.05) - 19.62708537782139) < 1e-9)
    ck('hard upper 1/rho: n_eff(1000,0.01) <= 100', single(1000, 0.01) <= 100.0)
    mat = [[1, .6, .6, 0], [.6, 1, .6, 0], [.6, .6, 1, 0], [0, 0, 0, 1]]
    ne, rb = n_eff_from_matrix(mat)
    ck('block matrix 3+1 formula', abs(rb - (3.6 / 12.0)) < 1e-12 and abs(ne - 4 / (1 + 3 * 0.3)) < 1e-12)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    decl = load_json(os.path.join(root, DECL_REL))
    errs = validate_declaration(decl)
    ck('repo declaration valid', not errs)
    rep1 = n_eff_from_matrix(matrix_for(decl))[0]
    lo = {f: max(0.0, v['rho_declared'] - 0.1) for f, v in decl['families'].items()}
    hi = {f: min(0.99, v['rho_declared'] + 0.1) for f, v in decl['families'].items()}
    lo_n = n_eff_from_matrix(matrix_for(decl, lo))[0]
    hi_n = n_eff_from_matrix(matrix_for(decl, hi))[0]
    ck('sensitivity brackets nominal', hi_n < rep1 < lo_n)
    rep = compute_report(root, decl)
    sens = rep['sensitivity']
    ck('sensitivity min/max labels ordered', sens['n_eff_min'] <= rep['n_eff'] <= sens['n_eff_max']
       and abs(sens['n_eff_min'] - hi_n) < 1e-6 and abs(sens['n_eff_max'] - lo_n) < 1e-6)
    passed = sum(1 for _n, ok in cases if ok)
    for n, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', n))
    print('SELFTEST %d/%d %s' % (passed, len(cases), 'OK' if passed == len(cases) else 'FAIL'))
    return 0 if passed == len(cases) else 1


def poison(root):
    decl = load_json(os.path.join(root, DECL_REL))
    cases = []

    def expect_fail(label, mut):
        d = copy.deepcopy(decl)
        mut(d)
        errs = validate_declaration(d)
        cases.append((label, bool(errs)))

    expect_fail('missing scope_note', lambda d: d['scope'].pop('scope_note'))
    expect_fail('scope_note does not disclose subset', lambda d: d['scope'].update(scope_note='subset'))
    expect_fail('nominal_n mismatch', lambda d: d['scope'].update(nominal_n=99))
    expect_fail('duplicate check id', lambda d: d['checks'][1].update(id=d['checks'][0]['id']))
    expect_fail('rho out of range', lambda d: d['families']['hash-canon'].update(rho_declared=1.2))
    expect_fail('rho declared as measured', lambda d: d['families']['hash-canon'].update(rho_source='measured'))
    expect_fail('unknown family', lambda d: d['checks'][0].update(family='nope'))
    passed = sum(1 for _l, ok in cases if ok)
    for label, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', label))
    print('POISON %d/%d %s' % (passed, len(cases), 'OK' if passed == len(cases) else 'FAIL'))
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if a.selftest:
        return selftest()
    if a.poison:
        return poison(root)
    if a.write:
        return cmd_write(root)
    if a.check:
        return cmd_check(root)
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
