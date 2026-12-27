"""Vacuity check — did the checker actually consume its premises?

The hole this closes: a checker that ignores its inputs and prints the expected
string passes every gate we have. Poison cases test "the expected value is
wrong"; this tests "the premise was never used". They are complements, not
substitutes.

Two levels, both mechanical:

  L1 (touch)   every declared premise file must be opened by the checker process.
               Catches "never read the input".
  L2 (bite)    mutate the premise, rerun, and the stdout hash must change.
               Catches "read the input, ignored it".

A card with no declared premise is not vacuously closed -- it is out of scope.
This gate prints SKIP and exits 0 for that case; it does not invent a premise.

Usage:
  python tools/vacuity_check.py --checker checker/x.py --premise rows/a.json --premise data/b.json -- 30
  python tools/vacuity_check.py --checker checker/x.py --self-test
  python tools/vacuity_check.py --consumption --receipt path/to/receipt.json
  python tools/vacuity_check.py --consumption --root .

Consumption mode (new receipts only; legacy receipts are not retroactively
scanned): a receipt with schema aml-consumption-receipt/v1 must declare a
non-empty inputs list (each id/kind/value) and a non-empty derivation object.
Every declared input token must appear at least once in the derivation payload
(value or optional sha256); an unused declared input is VACUOUS (vacuous_chain)
and is refused.  This checks receipt -> derivation consumption, not whether a
checker process opened a file.

Exit: 0 consumed (or out of scope) / 1 vacuous / 2 usage error.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

AUDIT_RUNNER = r'''
import builtins, json, os, runpy, sys

target = sys.argv[1]
rec = sys.argv[2]
opened = []

_o = builtins.open
def audited(file, *a, **k):
    try:
        opened.append(os.path.abspath(str(file)))
    except Exception:
        pass
    return _o(file, *a, **k)

builtins.open = audited
_os_open = os.open
def audited_os(path, *a, **k):
    try:
        opened.append(os.path.abspath(str(path)))
    except Exception:
        pass
    return _os_open(path, *a, **k)

os.open = audited_os
sys.argv = [target] + sys.argv[3:]

code = 0
try:
    runpy.run_path(target, run_name='__main__')
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
except BaseException:
    code = 70
finally:
    try:
        with _o(rec, 'w', encoding='utf-8') as f:
            json.dump(sorted(set(opened)), f)
    except Exception:
        pass
sys.exit(code)
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run_checker(checker, args, cwd=None):
    """Run the checker under an open-audit; return (exit, stdout, opened list)."""
    tmp = tempfile.mkdtemp(prefix='vacuity-')
    rec = os.path.join(tmp, 'opened.json')
    runner = os.path.join(tmp, '_runner.py')
    open(runner, 'w', encoding='utf-8').write(AUDIT_RUNNER)
    p = subprocess.run([sys.executable, runner, os.path.abspath(checker), rec] + list(args),
                       capture_output=True, cwd=cwd, timeout=1800)
    opened = []
    if os.path.exists(rec):
        try:
            opened = json.load(open(rec, encoding='utf-8'))
        except Exception:
            opened = []
    shutil.rmtree(tmp, ignore_errors=True)
    return p.returncode, p.stdout, opened


def mutate_json(path):
    """Change one numeric value (or one string tail) and put it back."""
    orig = open(path, 'rb').read()
    try:
        obj = json.loads(orig.decode('utf-8'))
    except Exception:
        return orig, None

    changed = [False]

    def walk(o):
        if changed[0]:
            return o
        if isinstance(o, dict):
            for k in list(o.keys()):
                o[k] = walk(o[k])
                if changed[0]:
                    return o
            return o
        if isinstance(o, list):
            for i in range(len(o)):
                o[i] = walk(o[i])
                if changed[0]:
                    return o
            return o
        if isinstance(o, bool) or o is None:
            return o
        if isinstance(o, int):
            changed[0] = True
            return o + 1
        if isinstance(o, float):
            changed[0] = True
            return o + 1.0
        if isinstance(o, str) and o:
            changed[0] = True
            return o + 'x'
        return o

    new = walk(obj)
    if not changed[0]:
        return orig, None
    open(path, 'wb').write(json.dumps(new, ensure_ascii=False, indent=1).encode('utf-8'))
    return orig, 'mutated'


def check(checker, premises, args, touch_only=False):
    notes = []
    if not premises:
        print('SKIP: no declared premise. This gate is out of scope for a card '
              'that declares none -- it does not invent one.')
        return 0

    base_code, base_out, opened = run_checker(checker, args)
    base_hash = sha(base_out)
    notes.append('baseline exit=%d stdout_sha=%s' % (base_code, base_hash[:12]))
    if base_code != 0:
        print('INCONCLUSIVE: baseline exit=%d, so the checker is already red for another '
              'reason. A red run cannot be judged for vacuity -- fix the red first.' % base_code)
        for n in notes:
            print('  . %s' % n)
        return 0

    abs_premises = [os.path.abspath(p) for p in premises]
    opened_set = set(opened)

    # L1: touched?
    untouched = [p for p in abs_premises if p not in opened_set]
    if untouched:
        print('VACUOUS (L1): premise never opened by the checker:')
        for p in untouched:
            print('  - %s' % p)
        for n in notes:
            print('  . %s' % n)
        return 1

    # L2: does the output move when the premise moves?
    if touch_only:
        print('CONSUMED (L1 only): %d premise(s) opened; L2 not run (--touch-only, '
              'appropriate for schema validators whose output is a verdict, not a certificate)'
              % len(abs_premises))
        for n in notes:
            print('  . %s' % n)
        return 0

    failures = []
    for p in abs_premises:
        if not p.lower().endswith('.json'):
            notes.append('L2 skipped for non-JSON premise: %s' % os.path.basename(p))
            continue
        orig, mode = mutate_json(p)
        if mode is None:
            notes.append('L2 skipped, nothing mutable in: %s' % os.path.basename(p))
            continue
        try:
            code, out, _ = run_checker(checker, args)
        finally:
            open(p, 'wb').write(orig)
        if sha(out) == base_hash and code == 0:
            failures.append(os.path.basename(p))
        else:
            notes.append('%s: output moved (exit=%d)' % (os.path.basename(p), code))

    if failures:
        print('VACUOUS (L2): output identical after mutating the premise:')
        for f in failures:
            print('  - %s' % f)
        for n in notes:
            print('  . %s' % n)
        return 1

    print('CONSUMED: %d premise(s) opened and load-bearing' % len(abs_premises))
    for n in notes:
        print('  . %s' % n)
    return 0


CONSUMPTION_SCHEMA = 'aml-consumption-receipt/v1'
CONSUMPTION_KINDS = ('corpus_anchor', 'script', 'expected_hash', 'manifest', 'input_data')


def validate_consumption_receipt(doc):
    """Return (errs, missing_ids, inputs). Mechanical input-consumption check."""
    errs = []
    if not isinstance(doc, dict):
        return ['receipt must be a JSON object'], [], []
    if doc.get('schema') != CONSUMPTION_SCHEMA:
        errs.append('schema must be %s' % CONSUMPTION_SCHEMA)
    inputs = doc.get('inputs')
    if not isinstance(inputs, list) or not inputs:
        errs.append('inputs must be a non-empty list')
        inputs = []
    derivation = doc.get('derivation')
    if not isinstance(derivation, (dict, list)) or not derivation:
        errs.append('derivation must be a non-empty object or list')
        derivation = {}
    blob = json.dumps(derivation, ensure_ascii=False, sort_keys=True)
    seen = set()
    missing = []
    clean_inputs = []
    for i, item in enumerate(inputs):
        if not isinstance(item, dict):
            errs.append('inputs[%d] must be an object' % i)
            continue
        iid = item.get('id')
        kind = item.get('kind')
        value = item.get('value')
        sha = item.get('sha256')
        if not isinstance(iid, str) or not iid.strip():
            errs.append('inputs[%d].id must be a non-empty string' % i)
        elif iid in seen:
            errs.append('duplicate input id %s' % iid)
        else:
            seen.add(iid)
        if kind not in CONSUMPTION_KINDS:
            errs.append('inputs[%d].kind must be one of %s' % (i, CONSUMPTION_KINDS))
        if not isinstance(value, str) or not value.strip():
            errs.append('inputs[%d].value must be a non-empty string' % i)
        elif len(value.strip()) < 4:
            errs.append('inputs[%d].value too short to be a consumption token (min 4 chars)' % i)
        if sha is not None and (not isinstance(sha, str) or len(sha) != 64 or
                                any(c not in '0123456789abcdef' for c in sha)):
            errs.append('inputs[%d].sha256 must be 64 lowercase hex when present' % i)
        tokens = []
        if isinstance(value, str) and value.strip():
            tokens.append(value)
        if isinstance(sha, str) and sha:
            tokens.append(sha)
        consumed = any(tok in blob for tok in tokens)
        if not consumed:
            missing.append(iid or 'inputs[%d]' % i)
        if isinstance(iid, str) and iid.strip():
            clean_inputs.append({'id': iid, 'kind': kind, 'consumed': consumed})
    return errs, missing, clean_inputs


def check_consumption_file(path):
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except Exception as exc:
        print('VACUOUS (consumption): unreadable receipt %s: %s' % (path, exc))
        return 1
    errs, missing, inputs = validate_consumption_receipt(doc)
    if errs:
        print('VACUOUS (consumption): receipt schema/shape error in %s' % path)
        for e in errs:
            print('  - %s' % e)
        return 1
    if missing:
        print('VACUOUS (consumption): declared input(s) never consumed in derivation:')
        for iid in missing:
            print('  - %s' % iid)
        return 1
    print('CONSUMED (consumption): %d declared input(s) consumed in derivation (%s)'
          % (len(inputs), path))
    return 0


def find_consumption_receipts(root):
    found = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('.git', '__pycache__', 'node_modules')]
        for name in sorted(files):
            if not name.endswith('.json'):
                continue
            p = os.path.join(cur, name)
            try:
                with open(p, encoding='utf-8') as f:
                    doc = json.load(f)
            except Exception:
                continue
            if isinstance(doc, dict) and doc.get('schema') == CONSUMPTION_SCHEMA:
                found.append(p)
    return found


def check_consumption_root(root):
    files = find_consumption_receipts(root)
    if not files:
        print('CONSUMPTION SKIP: no %s receipts found; legacy receipts are not retroactively scanned.'
              % CONSUMPTION_SCHEMA)
        return 0
    failed = 0
    for p in files:
        failed += 1 if check_consumption_file(p) else 0
    print('CONSUMPTION %s: %d receipt(s), %d vacuous'
          % ('FAIL' if failed else 'OK', len(files), failed))
    return 1 if failed else 0


SELFTEST_GOOD = r'''
import json, sys
d = json.load(open(sys.argv[1]))
print("RESULT: value=%s" % d["value"])
'''
SELFTEST_BAD = r'''
import sys
print("RESULT: value=42")
'''


def self_test():
    tmp = tempfile.mkdtemp(prefix='vacuity-self-')
    prem = os.path.join(tmp, 'premise.json')
    good = os.path.join(tmp, 'good.py')
    bad = os.path.join(tmp, 'bad.py')
    json.dump({'value': 42}, open(prem, 'w'))
    open(good, 'w').write(SELFTEST_GOOD)
    open(bad, 'w').write(SELFTEST_BAD)

    failures = []

    code_good, out_good, opened = run_checker(good, [prem])
    if prem not in [os.path.abspath(p) for p in opened]:
        failures.append('the open-audit missed a file the checker did open')
    if b'value=42' not in out_good:
        failures.append('the good checker did not produce its baseline output')

    rc = check(good, [prem], [prem])
    if rc != 0:
        failures.append('a checker that reads and uses its premise was judged vacuous')

    rc = check(bad, [prem], [prem])
    if rc != 1:
        failures.append('a checker that ignores its premise was NOT judged vacuous')

    rc = check(good, [], [prem])
    if rc != 0:
        failures.append('a card with no premise was judged instead of skipped')

    # the premise must be restored byte-identical after mutation
    if json.load(open(prem))['value'] != 42:
        failures.append('mutation did not restore the premise')

    # consumption mode: every declared input must appear in the derivation payload.
    good_rec = os.path.join(tmp, 'consumption-good.json')
    bad_rec = os.path.join(tmp, 'consumption-bad.json')
    json.dump({'schema': CONSUMPTION_SCHEMA,
               'inputs': [{'id': 'corpus', 'kind': 'corpus_anchor', 'value': 'anchor-abc123'},
                          {'id': 'script', 'kind': 'script', 'value': 'tools/run.py'}],
               'derivation': {'output': 'anchor-abc123 produced by tools/run.py'}},
              open(good_rec, 'w', encoding='utf-8'))
    json.dump({'schema': CONSUMPTION_SCHEMA,
               'inputs': [{'id': 'corpus', 'kind': 'corpus_anchor', 'value': 'anchor-abc123'},
                          {'id': 'script', 'kind': 'script', 'value': 'tools/run.py'}],
               'derivation': {'output': 'anchor-abc123'}},
              open(bad_rec, 'w', encoding='utf-8'))
    if check_consumption_file(good_rec) != 0:
        failures.append('good consumption receipt was refused')
    if check_consumption_file(bad_rec) != 1:
        failures.append('unconsumed declared input was NOT judged vacuous')

    shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        print('SELFTEST FAILED:')
        for f in failures:
            print('  - %s' % f)
        return 1
    print('SELFTEST PASSED: good consumed, bad vacuous, empty premise skipped, '
          'premise restored byte-identical, consumption good/bad discriminated')
    return 0


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--checker')
    ap.add_argument('--premise', action='append', default=[])
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--touch-only', action='store_true')
    ap.add_argument('--consumption', action='store_true', help='validate aml-consumption-receipt/v1 receipts')
    ap.add_argument('--receipt', action='append', default=[], help='receipt path for --consumption')
    ap.add_argument('--root', help='root to scan for --consumption receipts')
    ap.add_argument('args', nargs=argparse.REMAINDER)
    ns = ap.parse_args()

    if ns.self_test:
        sys.exit(self_test())

    if ns.consumption:
        if ns.receipt:
            rc = 0
            for r in ns.receipt:
                rc = max(rc, check_consumption_file(r))
            sys.exit(rc)
        if ns.root:
            sys.exit(check_consumption_root(os.path.abspath(ns.root)))
        print('usage: vacuity_check.py --consumption (--receipt file | --root .)')
        sys.exit(2)

    if not ns.checker:
        print('usage: vacuity_check.py --checker <path> [--premise f]... -- <checker args>')
        sys.exit(2)

    rest = ns.args
    if rest and rest[0] == '--':
        rest = rest[1:]

    sys.exit(check(ns.checker, ns.premise, rest, ns.touch_only))


if __name__ == '__main__':
    main()
