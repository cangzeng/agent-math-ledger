#!/usr/bin/env python3
"""residual_census.py -- classify every external rejection on two axes, then tally.

Axes:
  residual_class: coverage_gap | implementation_drift | criterion_suspension
  address:        object | criterion | medium

Every rejection in data/external-rejections.json must carry both fields plus a
non-empty classification_basis.  A missing/unknown value fails the check; no
"network was flaky" style un-actionable label is allowed.  Existing rejection
reason text is left byte-for-byte intact.

Usage:
  python tools/residual_census.py --root . --write
  python tools/residual_census.py --root . --check
  python tools/residual_census.py --selftest
  python tools/residual_census.py --root . --poison
"""
import argparse
import copy
import json
import os
import sys
import tempfile

REJ_REL = 'data/external-rejections.json'
CENSUS_REL = 'data/residual-census.json'
CLASSES = ('coverage_gap', 'implementation_drift', 'criterion_suspension')
ADDRESSES = ('object', 'criterion', 'medium')
FORBIDDEN = ('unclassified', 'unknown', 'tbd', 'n/a', 'network')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def validate_rows(rows):
    errs = []
    if not isinstance(rows, list):
        return ['rejections must be a list']
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            errs.append('rejections[%d] must be an object' % i)
            continue
        tag = r.get('pr') or 'rejections[%d]' % i
        rc = r.get('residual_class')
        ad = r.get('address')
        basis = r.get('classification_basis')
        if rc not in CLASSES:
            errs.append('%s: residual_class must be one of %s, got %r' % (tag, CLASSES, rc))
        if ad not in ADDRESSES:
            errs.append('%s: address must be one of %s, got %r' % (tag, ADDRESSES, ad))
        for field, value in (('residual_class', rc), ('address', ad), ('reason', r.get('reason')), ('classification_basis', basis)):
            if isinstance(value, str) and any(w in value.lower().split() for w in FORBIDDEN):
                errs.append('%s: forbidden un-actionable wording in %s: %r' % (tag, field, value))
        if not isinstance(basis, str) or not basis.strip():
            errs.append('%s: classification_basis must be non-empty' % tag)
    return errs


def build_census(doc):
    rows = doc.get('rejections')
    errs = validate_rows(rows)
    if errs:
        raise ValueError('; '.join(errs))
    grid = {c: {a: 0 for a in ADDRESSES} for c in CLASSES}
    labels = {c: {a: [] for a in ADDRESSES} for c in CLASSES}
    for r in rows:
        c, a = r['residual_class'], r['address']
        grid[c][a] += 1
        labels[c][a].append(r.get('pr', '?'))
    return {
        'schema': 'aml-residual-census/v1',
        'as_of': doc.get('as_of', '2026-12-27'),
        'source': REJ_REL,
        'total': len(rows),
        'classes': list(CLASSES),
        'addresses': list(ADDRESSES),
        'grid': grid,
        'cells': labels,
        'note': '3x3 census of gate rejections; zero cells are counted, not hidden. Classification is manual and basis-bearing; reason text is unchanged.',
    }


def cmd_write(root):
    doc = load_json(os.path.join(root, REJ_REL))
    rep = build_census(doc)
    with open(os.path.join(root, CENSUS_REL), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('RESIDUAL-CENSUS total=%d grid=%s' % (rep['total'], json.dumps(rep['grid'], ensure_ascii=False)))
    print('WROTE %s' % CENSUS_REL)
    return 0


def cmd_check(root):
    doc = load_json(os.path.join(root, REJ_REL))
    rep = build_census(doc)
    stored = load_json(os.path.join(root, CENSUS_REL))
    if stored != rep:
        print('FAIL: %s does not match recomputation from %s' % (CENSUS_REL, REJ_REL))
        return 1
    print('RESIDUAL-CENSUS total=%d grid=%s' % (rep['total'], json.dumps(rep['grid'], ensure_ascii=False)))
    print('RESIDUAL-CENSUS OK')
    return 0


def selftest():
    doc = {'as_of': '2026-12-27', 'rejections': [
        {'pr': 'p#1', 'reason': 'missing origin', 'residual_class': 'coverage_gap',
         'address': 'object', 'classification_basis': 'object absent'},
        {'pr': 'p#2', 'reason': 'hash mismatch', 'residual_class': 'implementation_drift',
         'address': 'object', 'classification_basis': 'bytes differ'},
    ]}
    cases = []

    def ck(name, cond):
        cases.append((name, bool(cond)))

    rep = build_census(doc)
    ck('census total', rep['total'] == 2)
    ck('grid cell counts', rep['grid']['coverage_gap']['object'] == 1 and
       rep['grid']['implementation_drift']['object'] == 1)
    ck('all 9 cells present', all(rep['grid'][c][a] >= 0 for c in CLASSES for a in ADDRESSES))
    bad = copy.deepcopy(doc); bad['rejections'][0].pop('residual_class')
    ck('missing class rejected', bool(validate_rows(bad['rejections'])))
    bad = copy.deepcopy(doc); bad['rejections'][0]['residual_class'] = 'unclassified'
    ck('unclassified wording rejected', bool(validate_rows(bad['rejections'])))
    bad = copy.deepcopy(doc); bad['rejections'][0]['address'] = 'network'
    ck('forbidden address rejected', bool(validate_rows(bad['rejections'])))
    passed = sum(1 for _n, ok in cases if ok)
    for n, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', n))
    print('SELFTEST %d/%d %s' % (passed, len(cases), 'OK' if passed == len(cases) else 'FAIL'))
    return 0 if passed == len(cases) else 1


def poison(root):
    doc = load_json(os.path.join(root, REJ_REL))
    cases = []

    def expect_fail(label, mut):
        d = copy.deepcopy(doc)
        mut(d)
        cases.append((label, bool(validate_rows(d['rejections']))))

    expect_fail('missing residual_class', lambda d: d['rejections'][0].pop('residual_class'))
    expect_fail('missing address', lambda d: d['rejections'][0].pop('address'))
    expect_fail('empty basis', lambda d: d['rejections'][0].update(classification_basis=''))
    expect_fail('unknown class', lambda d: d['rejections'][0].update(residual_class='misc'))
    expect_fail('forbidden network wording', lambda d: d['rejections'][0].update(classification_basis='network issue'))
    passed = sum(1 for _l, ok in cases if ok)
    for l, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', l))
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
