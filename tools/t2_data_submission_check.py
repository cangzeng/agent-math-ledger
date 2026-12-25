#!/usr/bin/env python3
"""t2_data_submission_check.py -- shape gate for T2 data-bounty manifests.

Schema: aml-t2-data-submission/v1
Judge : aml-t2-data-submission-judge/v1

This is a SHAPE check only.  It proves the manifest is well formed, bound to a
real data_artifact T2 action, and that every declared evidence file exists with
the declared sha256.  It does NOT verify the truth, relevance, or sufficiency
of the data, does NOT accept the card, does NOT change a tier, and never earns
a receipt.  The registrar reviews every submission manually.

Usage:
  python3 tools/t2_data_submission_check.py --root . --card ROW-2026-0001/O1 \
      --manifest submissions/t2/ROW-2026-0001/O1/manifest.json
  python3 tools/t2_data_submission_check.py --selftest
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

MANIFEST_SCHEMA = 'aml-t2-data-submission/v1'
JUDGE_SCHEMA = 'aml-t2-data-submission-judge/v1'
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}(?:[T ].*)?$')
PLACEHOLDERS = {
    '', 'tbd', 'todo', 'n/a', 'na', 'none', 'unknown', '待定', '待补', '无',
    '待填写', '占位', 'placeholder', '-', 'null',
}
DATA_HINT = (
    'EXPECTED_DELIVERABLE: aml-t2-data-submission/v1 manifest plus evidence files '
    '(see T2-ACTIONS.md, lane data_artifact). A checker, verdict, or prose-only note '
    'is not accepted on a T2 data action.')


class CheckError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    with open(path, 'rb') as fh:
        return _sha256_bytes(fh.read())


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception as ex:
        raise CheckError('D0', 'cannot read JSON %s: %s' % (path, ex))


def _text(value, field, code, min_len=1):
    if not isinstance(value, str):
        raise CheckError(code, '%s must be a string' % field)
    s = value.strip()
    if s.lower() in PLACEHOLDERS:
        raise CheckError(code, '%s must not be empty or a placeholder' % field)
    if len(s) < min_len:
        raise CheckError(code, '%s has too few non-whitespace characters' % field)
    return s


def _text_array(value, field, code, allow_empty=True):
    if not isinstance(value, list):
        raise CheckError(code, '%s must be an array' % field)
    if not allow_empty and not value:
        raise CheckError(code, '%s must be non-empty' % field)
    out = []
    for i, item in enumerate(value):
        out.append(_text(item, '%s[%d]' % (field, i), code))
    return out


def _safe_relative(base_dir, rel, code='D4'):
    if not isinstance(rel, str) or not rel.strip():
        raise CheckError(code, 'file path must be a non-empty relative path')
    norm = rel.replace('\\', '/')
    if norm.startswith('/') or os.path.isabs(rel) or any(p == '..' for p in norm.split('/')):
        raise CheckError(code, 'file path must not be absolute or contain ..')
    base_real = os.path.realpath(base_dir)
    full = os.path.realpath(os.path.join(base_real, norm))
    try:
        common = os.path.commonpath([base_real, full])
    except ValueError:
        common = ''
    if common != base_real:
        raise CheckError(code, 'file path escapes the manifest directory')
    if not os.path.isfile(full):
        raise CheckError(code, 'evidence file not found: %s' % rel)
    return full


def _load_action(root, card_id):
    path = os.path.join(root, 'data', 't2-actions.json')
    if not os.path.isfile(path):
        raise CheckError('D1', 'data/t2-actions.json missing; cannot resolve T2 action')
    doc = _read_json(path)
    actions = doc.get('actions') if isinstance(doc, dict) else None
    if not isinstance(actions, list):
        raise CheckError('D1', 'data/t2-actions.json has no actions array')
    for a in actions:
        if isinstance(a, dict) and a.get('card_id') == card_id:
            if a.get('lane') != 'data_artifact':
                raise CheckError(
                    'D1', 'card %s is T2 action lane=%r, not data_artifact. %s'
                    % (card_id, a.get('lane'), DATA_HINT))
            return a
    raise CheckError('D1', 'card %s is not a T2 action. %s' % (card_id, DATA_HINT))


def _manifest_path(root, card_id, manifest_arg):
    if manifest_arg:
        return manifest_arg if os.path.isabs(manifest_arg) else os.path.join(root, manifest_arg)
    rid, sid = card_id.split('/', 1)
    return os.path.join(root, 'submissions', 't2', rid, sid, 'manifest.json')


def check_manifest(root, card_id, manifest_path):
    """Return (judge_dict, exit_code)."""
    root = os.path.abspath(root)
    manifest_path = _manifest_path(root, card_id, manifest_path)
    base = {
        'schema': JUDGE_SCHEMA,
        'card_id': card_id,
        'manifest': manifest_path,
        'state': 'REFUSED',
        'failed_check': None,
        'detail': None,
        'flags': {
            'shape_only': True,
            'accepted': False,
            'changes_row_state': False,
            'changes_tier': False,
            'receipt_eligible': False,
        },
    }
    try:
        action = _load_action(root, card_id)
        doc = _read_json(manifest_path)
        if not isinstance(doc, dict):
            raise CheckError('D0', 'manifest must be a JSON object')
        if doc.get('schema') != MANIFEST_SCHEMA:
            raise CheckError('D0', 'schema must be %s. %s'
                             % (MANIFEST_SCHEMA, DATA_HINT))
        base['action_id'] = action.get('action_id')
        if doc.get('action_id') != action.get('action_id'):
            raise CheckError('D1', 'action_id must equal %s' % action.get('action_id'))
        if doc.get('card_id') != card_id:
            raise CheckError('D1', 'card_id must equal %s' % card_id)
        author = doc.get('author')
        if author is not None:
            if not isinstance(author, dict):
                raise CheckError('D1', 'author must be an object with github_account')
            _text(author.get('github_account'), 'author.github_account', 'D1')
        _text(doc.get('summary'), 'summary', 'D2', min_len=8)
        prov = doc.get('provenance')
        if not isinstance(prov, dict):
            raise CheckError('D2', 'provenance must be an object with source_url or source_file, retrieved_at, locator')
        src_url = prov.get('source_url')
        src_file = prov.get('source_file')
        if src_url is not None:
            src_url = _text(src_url, 'provenance.source_url', 'D2')
            if not (src_url.startswith('http://') or src_url.startswith('https://')):
                raise CheckError('D2', 'provenance.source_url must start with http:// or https://')
        if src_file is not None:
            src_file = _text(src_file, 'provenance.source_file', 'D2')
        if not src_url and not src_file:
            raise CheckError('D2', 'provenance needs at least one of source_url or source_file')
        retrieved = _text(prov.get('retrieved_at'), 'provenance.retrieved_at', 'D2')
        if not DATE_RE.match(retrieved):
            raise CheckError('D2', 'provenance.retrieved_at must start with an ISO date YYYY-MM-DD')
        if 'locator' in prov and prov.get('locator') is not None:
            _text(prov.get('locator'), 'provenance.locator', 'D2')
        files = doc.get('files')
        if not isinstance(files, list):
            raise CheckError('D3', 'files must be an array')
        manifest_dir = os.path.dirname(os.path.abspath(manifest_path))
        seen = set()
        for i, item in enumerate(files):
            if not isinstance(item, dict):
                raise CheckError('D3', 'files[%d] must be an object' % i)
            rel = item.get('path')
            if not isinstance(rel, str) or not rel.strip():
                raise CheckError('D3', 'files[%d].path must be a non-empty relative path' % i)
            if rel in seen:
                raise CheckError('D3', 'duplicate files path: %s' % rel)
            seen.add(rel)
            sha = str(item.get('sha256') or '').strip().lower()
            if not HEX64_RE.match(sha):
                raise CheckError('D3', 'files[%d].sha256 must be 64-hex lowercase' % i)
            full = _safe_relative(manifest_dir, rel, 'D3')
            got = _sha256_file(full)
            if got != sha:
                raise CheckError('D3', 'sha256 mismatch for %s: file=%s declared=%s' % (rel, got, sha))
        if not files and not src_url:
            raise CheckError('D3', 'at least one evidence file or a source_url is required')
        _text_array(doc.get('limitations', []), 'limitations', 'D4', allow_empty=True)
    except CheckError as ex:
        base['failed_check'] = ex.code
        base['detail'] = ex.message
        return base, (2 if ex.code == 'D0' else 1)

    base['state'] = 'DATA_SUBMISSION_WELL_FORMED'
    base['detail'] = (
        'shape valid; bound to %s; file hashes match; NOT accepted, NOT a tier change, '
        'NOT receipt_eligible' % action.get('action_id'))
    return base, 0


def selftest():
    root = tempfile.mkdtemp(prefix='t2-data-selftest-')
    checks = 0
    try:
        os.makedirs(os.path.join(root, 'data'))
        os.makedirs(os.path.join(root, 'submissions', 't2', 'ROW-2026-9001', 'O1'))
        action = {
            'action_id': 'T2-ACT-ROW-2026-9001-O1',
            'card_id': 'ROW-2026-9001/O1',
            'lane': 'data_artifact',
        }
        with open(os.path.join(root, 'data', 't2-actions.json'), 'w', encoding='utf-8') as fh:
            json.dump({'schema': 'aml-t2-actions/v1', 'actions': [action]}, fh)
        evidence = b'raw evidence\n'
        evidence_path = os.path.join(root, 'submissions', 't2', 'ROW-2026-9001', 'O1', 'evidence.txt')
        with open(evidence_path, 'wb') as fh:
            fh.write(evidence)
        manifest = {
            'schema': MANIFEST_SCHEMA,
            'action_id': 'T2-ACT-ROW-2026-9001-O1',
            'card_id': 'ROW-2026-9001/O1',
            'author': {'github_account': 'tester'},
            'summary': 'A public artifact locator with timestamp and sha256.',
            'provenance': {
                'source_url': 'https://example.org/artifact',
                'retrieved_at': '2026-12-25',
                'locator': 'page 1 table 1',
            },
            'files': [{
                'path': 'evidence.txt',
                'sha256': _sha256_bytes(evidence),
            }],
            'limitations': ['no independent mirror yet'],
        }
        mpath = os.path.join(root, 'submissions', 't2', 'ROW-2026-9001', 'O1', 'manifest.json')

        def write(doc):
            with open(mpath, 'w', encoding='utf-8') as fh:
                json.dump(doc, fh)

        write(manifest)
        j, c = check_manifest(root, 'ROW-2026-9001/O1', mpath)
        assert c == 0 and j['state'] == 'DATA_SUBMISSION_WELL_FORMED', j
        assert j['flags']['accepted'] is False and j['flags']['changes_tier'] is False
        checks += 1

        def refuse(mutate, code):
            nonlocal checks
            d = json.loads(json.dumps(manifest))
            mutate(d)
            write(d)
            j, c = check_manifest(root, 'ROW-2026-9001/O1', mpath)
            want_c = 2 if code == 'D0' else 1
            assert c == want_c and j['state'] == 'REFUSED' and j['failed_check'] == code, (code, j)
            checks += 1

        refuse(lambda d: d.__setitem__('schema', 'wrong/v1'), 'D0')
        refuse(lambda d: d.__setitem__('action_id', 'T2-ACT-WRONG'), 'D1')
        refuse(lambda d: d.__setitem__('author', 'not-an-object'), 'D1')
        refuse(lambda d: d['provenance'].pop('retrieved_at'), 'D2')
        refuse(lambda d: d['provenance'].__setitem__('source_url', 'ftp://x'), 'D2')
        refuse(lambda d: d['files'][0].__setitem__('sha256', '0' * 64), 'D3')
        refuse(lambda d: d['files'][0].__setitem__('path', '../escape.txt'), 'D3')
        def no_evidence(d):
            d['files'] = []
            d['provenance'].pop('source_url')
            d['provenance']['source_file'] = 'original-not-in-repo.log'
        refuse(no_evidence, 'D3')
        refuse(lambda d: d.__setitem__('limitations', 'none'), 'D4')
        j, c = check_manifest(root, 'ROW-2026-9999/O1', mpath)
        assert c == 1 and j['failed_check'] == 'D1', j
        checks += 1

        url_only = json.loads(json.dumps(manifest))
        url_only['files'] = []
        write(url_only)
        j, c = check_manifest(root, 'ROW-2026-9001/O1', mpath)
        assert c == 0 and j['state'] == 'DATA_SUBMISSION_WELL_FORMED', j
        checks += 1
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print('T2-DATA-SUBMISSION-SELFTEST OK (%d checks)' % checks)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='shape gate for T2 data-bounty manifests')
    ap.add_argument('--root', default='.')
    ap.add_argument('--card')
    ap.add_argument('--manifest')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.card:
        ap.error('--card is required unless --selftest is used')
    judge, code = check_manifest(args.root, args.card, args.manifest)
    text = json.dumps(judge, ensure_ascii=False, indent=2) + '\n'
    if args.json:
        sys.stdout.write(text)
    else:
        print('T2-DATA %s failed_check=%s detail=%s'
              % (judge['state'], judge['failed_check'], judge['detail']))
    return code


if __name__ == '__main__':
    sys.exit(main())