#!/usr/bin/env python3
"""canons_check.py -- pin immutable canon implementation files by SHA-256.

Registry: tools/canons/registry.json (schema aml-canons/v1).
A canon file is immutable: any byte edit changes code_sha256 and is refused.
A new canon rule must be a new file with a new canon_id.

Usage:
  python tools/canons_check.py --root .
  python tools/canons_check.py --selftest
"""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile

REGISTRY_REL = 'tools/canons/registry.json'
REGISTRY_SCHEMA = 'aml-canons/v1'
HEX64 = set('0123456789abcdef')


def _is_hex64(value):
    return isinstance(value, str) and len(value) == 64 and all(c in HEX64 for c in value)


def _sha256_file(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_registry(root):
    path = os.path.join(os.path.abspath(root), REGISTRY_REL.replace('/', os.sep))
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get('schema') != REGISTRY_SCHEMA:
        raise ValueError('registry schema must be %s' % REGISTRY_SCHEMA)
    entries = data.get('canons')
    if not isinstance(entries, list):
        raise ValueError('registry.canons must be a list')
    return entries


def _entry_path(root, entry):
    rel = entry.get('file')
    if not isinstance(rel, str) or not rel or os.path.isabs(rel):
        raise ValueError('canon file must be a relative path')
    if '..' in rel.replace('\\', '/').split('/'):
        raise ValueError('canon file escapes root: %s' % rel)
    return os.path.join(os.path.abspath(root), rel.replace('/', os.sep))


def resolve(root, canon_id, declared_code_sha=None):
    """Resolve and verify a canon id; return the loaded module and entry."""
    entries = [e for e in load_registry(root) if isinstance(e, dict) and e.get('canon_id') == canon_id]
    if len(entries) != 1:
        raise ValueError('canon_id %r must match exactly one registry entry (got %d)' % (canon_id, len(entries)))
    entry = entries[0]
    path = _entry_path(root, entry)
    if not os.path.isfile(path):
        raise ValueError('canon file missing: %s' % entry.get('file'))
    actual = _sha256_file(path)
    pinned = entry.get('code_sha256')
    if not _is_hex64(pinned) or actual != pinned:
        raise ValueError('canon registry hash mismatch for %s: file %s registry %r'
                         % (canon_id, actual, pinned))
    if declared_code_sha is not None and declared_code_sha != actual:
        raise ValueError('declared canon_code_sha256 %r != file %s for %s'
                         % (declared_code_sha, actual, canon_id))
    mod_name = 'aml_canon_' + ''.join(c if c.isalnum() else '_' for c in canon_id)
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise ValueError('cannot load canon module %s' % entry.get('file'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if getattr(module, 'CANON_ID', None) != canon_id:
        raise ValueError('canon module CANON_ID %r != registry canon_id %r'
                         % (getattr(module, 'CANON_ID', None), canon_id))
    if not callable(getattr(module, 'normalize', None)):
        raise ValueError('canon module %s has no callable normalize()' % canon_id)
    return module, entry


def check(root):
    errs = []
    ok = []
    try:
        entries = load_registry(root)
    except Exception as ex:  # noqa: BLE001
        return ['registry unreadable: %s' % ex], ok
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errs.append('canon registry entry must be an object')
            continue
        cid = entry.get('canon_id')
        if not isinstance(cid, str) or not cid:
            errs.append('canon registry entry missing canon_id')
            continue
        if cid in seen:
            errs.append('duplicate canon_id %s' % cid)
            continue
        seen.add(cid)
        try:
            resolve(root, cid, entry.get('code_sha256'))
            ok.append(cid)
        except Exception as ex:  # noqa: BLE001
            errs.append('%s: %s' % (cid, ex))
    if not entries:
        errs.append('canon registry has no entries')
    return errs, ok


def selftest():
    td = tempfile.mkdtemp(prefix='canons-check-')
    try:
        d = os.path.join(td, 'tools', 'canons')
        os.makedirs(d)
        src = "CANON_ID = 'test-lf'\ndef normalize(b):\n    return b.replace(b'\\r\\n', b'\\n')\n"
        fp = os.path.join(d, 'canon_test_lf.py')
        with open(fp, 'wb') as f:
            f.write(src.encode('utf-8'))
        h = _sha256_file(fp)
        reg = {'schema': REGISTRY_SCHEMA, 'canons': [
            {'canon_id': 'test-lf', 'file': 'tools/canons/canon_test_lf.py', 'code_sha256': h}]}
        with open(os.path.join(d, 'registry.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(reg, f)
        errs, ok = check(td)
        good_ok = not errs and ok == ['test-lf']

        # Edit the canon file after pinning: registry hash must fail.
        with open(fp, 'ab') as f:
            f.write(b'\n# edited\n')
        errs2, _ = check(td)
        good_tamper = any('hash mismatch' in e for e in errs2)

        # Declared code sha must match the file.
        with open(fp, 'wb') as f:
            f.write(src.encode('utf-8'))
        try:
            resolve(td, 'test-lf', '0' * 64)
            good_decl = False
        except ValueError:
            good_decl = True

        ok_all = good_ok and good_tamper and good_decl
        print('  %s registry positive' % ('PASS' if good_ok else 'FAIL'))
        print('  %s tampered canon refused' % ('PASS' if good_tamper else 'FAIL'))
        print('  %s declared sha mismatch refused' % ('PASS' if good_decl else 'FAIL'))
        print('CANONS-CHECK SELFTEST %s' % ('OK' if ok_all else 'FAIL'))
        return 0 if ok_all else 1
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs, ok = check(a.root)
    for e in errs:
        print('::error::' + e)
    for cid in ok:
        print('OK canon %s' % cid)
    print('RESULT: %s' % ('FAIL' if errs else 'CANONS OK'))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())