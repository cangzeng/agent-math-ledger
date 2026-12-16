#!/usr/bin/env python3
"""rules_lint.py -- rules-supply ledger linter (data/rules-ledger.json).

Checks:
  1. every "## Art. N" heading in docs/RULEBOOK-v0.3.md has RB-v0.3-ARTN in the ledger
  2. every live/candidate source path exists
  3. every retired entry has a non-empty retired_reason
  4. YYYY-MM-DD order: added <= retired (if retired) <= today
  5. ids are unique; status is live|candidate|retired
  6. every R-rule / article in docs/RULES.md, RULEBOOK v0.1/v0.2, and the two
     amendment drafts maps to a ledger entry

Usage: python tools/rules_lint.py [--root .] [--selftest]
"""
import argparse, copy, datetime, json, os, re, sys, tempfile

STATUSES = ('live', 'candidate', 'retired')
ART = re.compile(r'^##\s+Art\.\s*(\d+)', re.M)
ARTICLE = re.compile(r'^##\s+Article\s+(\d+)', re.M)
RULE = re.compile(r'^##\s+(R\d+)\b', re.M)


def load(root):
    with open(os.path.join(root, 'data', 'rules-ledger.json'), encoding='utf-8') as f:
        return json.load(f)


def read_doc(root, rel, errs):
    try:
        with open(os.path.join(root, rel), encoding='utf-8') as f:
            return f.read()
    except OSError as e:
        errs.append('%s unreadable: %s' % (rel, e))
        return ''


def lint(root, today=None):
    today = today or datetime.date.today().isoformat()
    try:
        data = load(root)
    except (OSError, ValueError) as e:
        return ['ledger unreadable: %s' % e]
    rules = data.get('rules')
    if not isinstance(rules, list):
        return ['rules must be a list']
    errs, seen = [], set()
    for r in rules:
        rid = r.get('id', '?')
        if rid in seen:
            errs.append('duplicate id %s' % rid)
        seen.add(rid)
        st = r.get('status')
        if st not in STATUSES:
            errs.append('%s: bad status %r' % (rid, st))
        src = (r.get('source') or '').split('#', 1)[0]
        if st in ('live', 'candidate') and (not src or not os.path.isfile(os.path.join(root, src))):
            errs.append('%s: source missing: %s' % (rid, src or '<empty>'))
        if st == 'retired' and not (r.get('retired_reason') or '').strip():
            errs.append('%s: retired_reason empty' % rid)
        try:
            added = datetime.date.fromisoformat(r.get('added') or '')
            if added.isoformat() > today:
                errs.append('%s: added in the future: %s' % (rid, added))
            if st == 'retired':
                retired = datetime.date.fromisoformat(r.get('retired') or '')
                if retired < added:
                    errs.append('%s: retired before added' % rid)
                if retired.isoformat() > today:
                    errs.append('%s: retired in the future: %s' % (rid, retired))
        except ValueError as e:
            errs.append('%s: bad date: %s' % (rid, e))

    # (1) v0.3 every Art. N heading has a ledger entry (original gate)
    text = read_doc(root, 'docs/RULEBOOK-v0.3.md', errs)
    for n in sorted({int(x) for x in ART.findall(text)}):
        if ('RB-v0.3-ART%d' % n) not in seen:
            errs.append('RULEBOOK-v0.3 Art.%d has no ledger entry RB-v0.3-ART%d' % (n, n))

    # (6) all other rule sources must map into the same ledger
    text = read_doc(root, 'docs/RULES.md', errs)
    for key in sorted(set(RULE.findall(text))):
        if ('RULES-%s' % key) not in seen:
            errs.append('RULES.md %s has no ledger entry RULES-%s' % (key, key))

    text = read_doc(root, 'docs/RULEBOOK-v0.1.md', errs)
    for n in sorted({int(x) for x in ARTICLE.findall(text)}):
        if ('RB-v0.1-ART%d' % n) not in seen:
            errs.append('RULEBOOK-v0.1 Article %d has no ledger entry RB-v0.1-ART%d' % (n, n))

    text = read_doc(root, 'docs/RULEBOOK-v0.2.md', errs)
    for n in sorted({int(x) for x in ARTICLE.findall(text)}):
        if ('RB-v0.1-ART%d' % n) not in seen and ('RB-v0.2-ART%d' % n) not in seen:
            errs.append('RULEBOOK-v0.2 Article %d has no ledger entry '
                        'RB-v0.1-ART%d / RB-v0.2-ART%d' % (n, n, n))

    for rel in ('docs/RULEBOOK-AMENDMENT-BACKEND-FAITHFULNESS.md',
                'docs/RULEBOOK-AMENDMENT-FORBIDDEN-ORGANS.md'):
        text = read_doc(root, rel, errs)
        for n in sorted({int(x) for x in ART.findall(text)}):
            if ('RB-v0.3-ART%d' % n) not in seen:
                errs.append('%s Art.%d has no ledger entry RB-v0.3-ART%d' % (rel, n, n))
    return errs


def selftest():
    def entry(rid, src, added='2026-12-04'):
        return {'id': rid, 'title': 'x', 'source': src, 'added': added,
                'status': 'live', 'pre_window': True, 'retired': None,
                'retired_reason': None}

    base = [
        entry('RULES-R1', 'docs/RULES.md#R1', '2026-11-27'),
        entry('RB-v0.1-ART1', 'docs/RULEBOOK-v0.1.md#Article-1', '2026-11-28'),
        entry('RB-v0.3-ART1', 'docs/RULEBOOK-v0.3.md#Art-1'),
        entry('RB-v0.3-ART15', 'docs/RULEBOOK-v0.3.md#Art-15', '2026-12-05'),
        entry('RB-v0.3-ART16', 'docs/RULEBOOK-v0.3.md#Art-16', '2026-12-05'),
    ]

    def drop(rid):
        def f(rs):
            rs[:] = [r for r in rs if r.get('id') != rid]
        return f

    cases = [
        ('unregistered v0.3 article', lambda rs: None, lambda doc: '## Art. 2 — y\n'),
        ('missing source', lambda rs: rs[0].update(source='docs/NOPE.md'), lambda doc: doc),
        ('empty retired_reason', lambda rs: rs.append({
            'id': 'R-X', 'title': 'x', 'source': 'docs/RULEBOOK-v0.3.md',
            'added': '2026-12-04', 'status': 'retired', 'pre_window': True,
            'retired': '2026-12-04', 'retired_reason': ''}), lambda doc: doc),
        ('future date', lambda rs: rs[0].update(added='2999-01-01'), lambda doc: doc),
        ('duplicate id', lambda rs: rs.append(copy.deepcopy(rs[0])), lambda doc: doc),
        ('unregistered RULES entry', drop('RULES-R1'), lambda doc: doc),
        ('unregistered v0.1 article', drop('RB-v0.1-ART1'), lambda doc: doc),
        ('unregistered amendment article', drop('RB-v0.3-ART15'), lambda doc: doc),
    ]
    caught = 0
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(__file__))) as td:
        os.makedirs(os.path.join(td, 'data'))
        os.makedirs(os.path.join(td, 'docs'))
        docs = {
            'RULES.md': '## R1 字段互斥\n',
            'RULEBOOK-v0.1.md': '## Article 1 — Objects\n',
            'RULEBOOK-v0.2.md': '## Article 1 — Objects\n',
            'RULEBOOK-AMENDMENT-BACKEND-FAITHFULNESS.md': '## Art. 16 — Fidelity tiers\n',
            'RULEBOOK-AMENDMENT-FORBIDDEN-ORGANS.md': '## Art. 15 — Forbidden organs\n',
        }

        def write(rules, doc):
            with open(os.path.join(td, 'data', 'rules-ledger.json'), 'w',
                      encoding='utf-8', newline='\n') as f:
                json.dump({'ledger': 'rules-ledger/v1', 'rules': rules}, f,
                          ensure_ascii=False, indent=2)
            for name, body in docs.items():
                with open(os.path.join(td, 'docs', name), 'w',
                          encoding='utf-8', newline='\n') as f:
                    f.write(body)
            with open(os.path.join(td, 'docs', 'RULEBOOK-v0.3.md'), 'w',
                      encoding='utf-8', newline='\n') as f:
                f.write(doc)

        doc0 = '## Art. 1 — x\n## Art. 15 — y\n## Art. 16 — z\n'
        write(base, doc0)
        base_errs = lint(td, '2026-12-16')
        if base_errs:
            print('SELFTEST BASE FAILED: ' + '; '.join(base_errs))
            return 1
        for name, mut, docf in cases:
            rs = copy.deepcopy(base)
            mut(rs)
            write(rs, docf(doc0))
            if lint(td, '2026-12-16'):
                print('CAUGHT', name)
                caught += 1
            else:
                print('MISSED', name)
    total = len(cases)
    print('SELFTEST %d/%d %s' % (caught, total, 'PASS' if caught == total else 'FAIL'))
    return 0 if caught == total else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs = lint(os.path.abspath(a.root))
    for e in errs:
        print('FAIL ' + e)
    print('RULES_LINT %s errors=%d' % ('PASS' if not errs else 'FAIL', len(errs)))
    return 0 if not errs else 1


if __name__ == '__main__':
    sys.exit(main())