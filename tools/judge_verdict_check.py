#!/usr/bin/env python3
"""judge_verdict_check.py -- validate aml-judge-verdict/v4 records and policy.

Legacy judge records without judge_verdict_schema/verdict are counted as
grandfathered and never failed. New records carrying either field must satisfy
v4: PASS / FAIL / UNDETERMINED, and UNDETERMINED must name
(account, cost_bearer, next_action) with the policy-pinned pair.

Usage:
  python tools/judge_verdict_check.py --root . --check
  python tools/judge_verdict_check.py --selftest
  python tools/judge_verdict_check.py --root . --poison
"""
import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import judge_verdict_v4 as jv  # noqa: E402

POLICY_REL = 'data/judge-verdict-policy.json'


def load_policy(root):
    return jv.load_policy(os.path.join(root, POLICY_REL))


def scan_repo(root):
    errs = []
    counts = {'legacy': 0, 'valid': 0, 'invalid': 0, 'files': 0}
    for cur, dirs, files in os.walk(os.path.join(root, 'submissions')):
        dirs[:] = [d for d in dirs if d not in ('__pycache__',)]
        for name in sorted(files):
            if not name.endswith('.json'):
                continue
            if not (name in ('judge.json', 'ci-judge.json', 'acceptance_check_output.json')
                    or name.startswith('judge-verdict')):
                continue
            p = os.path.join(cur, name)
            try:
                doc = json.load(open(p, encoding='utf-8'))
            except Exception as exc:
                errs.append('%s: invalid JSON: %s' % (os.path.relpath(p, root), exc))
                continue
            if not isinstance(doc, dict):
                continue
            e, status = jv.validate_record(doc)
            if status == 'legacy' and not e:
                counts['legacy'] += 1
                continue
            counts['files'] += 1
            counts[status] += 1
            for msg in e:
                errs.append('%s: %s' % (os.path.relpath(p, root), msg))
    return errs, counts


def cmd_check(root):
    policy_errs = jv.validate_policy(json.load(open(os.path.join(root, POLICY_REL), encoding='utf-8')))
    errs, counts = scan_repo(root)
    errs = policy_errs + errs
    for e in errs:
        print('FAIL ' + e)
    print('JUDGE-VERDICT %s errors=%d valid=%d legacy_grandfathered=%d invalid=%d'
          % ('PASS' if not errs else 'FAIL', len(errs), counts['valid'],
             counts['legacy'], counts['invalid']))
    return 0 if not errs else 1


def fixtures():
    good_pass = {'judge_verdict_schema': jv.SCHEMA, 'verdict': 'PASS'}
    good_fail = {'judge_verdict_schema': jv.SCHEMA, 'verdict': 'FAIL'}
    good_und = {'judge_verdict_schema': jv.SCHEMA, 'verdict': 'UNDETERMINED',
                'undetermined': jv.make_undetermined('missing_certificate')}
    legacy = {'state': 'ARTIFACT_STATED', 'closure_allowed': False}
    return good_pass, good_fail, good_und, legacy


def selftest():
    good_pass, good_fail, good_und, legacy = fixtures()
    cases = []

    def ck(name, cond):
        cases.append((name, bool(cond)))

    ck('policy on disk valid', not jv.validate_policy(
        json.load(open(os.path.join(os.path.dirname(HERE), POLICY_REL), encoding='utf-8'))))
    for name, rec in [('PASS', good_pass), ('FAIL', good_fail), ('UNDETERMINED', good_und)]:
        e, st = jv.validate_record(rec)
        ck('%s record valid' % name, not e and st == 'valid')
    e, st = jv.validate_record(legacy)
    ck('legacy record grandfathered', not e and st == 'legacy')
    bad = copy.deepcopy(good_und)
    bad['undetermined']['cost_bearer'] = 'acquisition_channel'
    ck('wrong cost bearer rejected', bool(jv.validate_record(bad)[0]))
    bad = copy.deepcopy(good_und)
    bad['undetermined'].pop('next_action')
    ck('missing next_action rejected', bool(jv.validate_record(bad)[0]))
    bad = copy.deepcopy(good_pass)
    bad['undetermined'] = jv.make_undetermined('missing_data')
    ck('PASS with undetermined rejected', bool(jv.validate_record(bad)[0]))
    qv = jv.measure_q_v([{'valid': False, 'accepted': True}, {'valid': False, 'accepted': False},
                         {'valid': True, 'accepted': True}, {'valid': True, 'accepted': False}])
    ck('q/v separated (q=0.5 v=0.5)', qv['q'] == 0.5 and qv['v'] == 0.5)
    qv0 = jv.measure_q_v([{'valid': True, 'accepted': True}])
    ck('empty denominator is UNMEASURED not 0', qv0['q'] == 'UNMEASURED' and qv0['v'] == 0.0)
    passed = sum(1 for _n, ok in cases if ok)
    for n, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', n))
    print('SELFTEST %d/%d %s' % (passed, len(cases), 'OK' if passed == len(cases) else 'FAIL'))
    return 0 if passed == len(cases) else 1


def poison(root):
    load_policy(root)
    good_pass, good_fail, good_und, legacy = fixtures()
    cases = []

    def expect_fail(label, mut):
        d = copy.deepcopy(good_und)
        mut(d)
        cases.append((label, bool(jv.validate_record(d)[0])))

    expect_fail('missing undetermined block', lambda d: d.pop('undetermined'))
    expect_fail('unknown account', lambda d: d['undetermined'].update(account='misc'))
    expect_fail('wrong cost bearer', lambda d: d['undetermined'].update(cost_bearer='acquisition_channel'))
    expect_fail('empty next_action', lambda d: d['undetermined'].update(next_action=''))
    expect_fail('verdict missing with schema present', lambda d: d.pop('verdict'))
    expect_fail('unknown verdict', lambda d: d.update(verdict='MAYBE'))
    passed = sum(1 for _l, ok in cases if ok)
    for l, ok in cases:
        print('%s  %s' % ('PASS' if ok else 'FAIL', l))
    print('POISON %d/%d %s' % (passed, len(cases), 'OK' if passed == len(cases) else 'FAIL'))
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if a.selftest:
        return selftest()
    if a.poison:
        return poison(root)
    return cmd_check(root)


if __name__ == '__main__':
    sys.exit(main())
