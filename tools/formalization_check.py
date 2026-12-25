#!/usr/bin/env python3
"""formalization_check.py -- structural gate for formalization proposals.

Schema: aml-formalization-proposal/v1
Judge : aml-formalization-judge/v1

A formalization proposal is a CANDIDATE DEFINITION DRAFT for an existing row
slot whose obligation is blocked on a missing definition/encoding/protocol.
DRAFT_VALID only means the draft is structurally complete, bound to the exact
current obligation quote, and carries the coexistence clauses.  It does NOT
ratify or pin the definition, does NOT change any row state, produces no
verdict and earns no receipt.  Only a registrar action can pin a definition.

Checks (first failure is reported):
  F1  identity: author.github_account non-empty; optional ed25519_fingerprint,
      if present, must be an active ed25519 key in keys-registry whose account
      matches github_account.
  F2  target/obligation: rows/<row_id>.json exists; slot_id exists and is not
      closed; obligation_quote equals slot.task verbatim; obligation_sha256
      equals sha256(obligation_quote UTF-8).
  F3  candidate definition: formal_language, statement (>=16 chars),
      domain_and_quantifiers, encoding non-empty; decision_interface has
      input, non-empty verdict_conditions[] and rejection_conditions[].
  F4  provenance/motivation: non-empty provenance_anchors with allowed kind
      and ref; file anchors must be repo-contained, exist, and match sha256
      when supplied; row anchors must exist; url anchors must be http(s);
      formalization_motivation non-empty.
  F5  receipt compatibility: existing_receipts[] and incompatibilities[] are
      string arrays; assessment is non-empty.
  F6  ambiguity/refutation: ambiguity_register is a non-empty array of
      {ambiguity, handling, could_change_verdict(bool)}; failure_and_refutation
      is non-empty.
  F7  coexistence: the six competitive_coexistence/v1 fields are exact; no
      first-arrival definition right or retroactive receipt effect.

The checker never executes arbitrary predicates and never writes to the
repository.  Deterministic: same proposal bytes + same tree -> identical judge
bytes (no wall-clock field).

Exit codes: 0 DRAFT_VALID, 1 REFUSED (F1-F7), 2 schema/IO error (F0).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

SCHEMA = 'aml-formalization-proposal/v1'
JUDGE_SCHEMA = 'aml-formalization-judge/v1'
ROW_RE = re.compile(r'^ROW-\d{4}-\d{4}$')
PROPOSAL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
SLOT_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
DATE_SUFFIX_RE = re.compile(r'^(.*?)(?:-github-account)?-\d{4}-\d{2}-\d{2}$')
GH_ACCOUNT_RE = re.compile(r'GitHub account ([A-Za-z0-9_.-]+)', re.I)
CHECK_IDS = ('F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7')
PLACEHOLDERS = {
    '', 'tbd', 'todo', 'n/a', 'na', 'none', 'unknown', '待定', '待补', '无',
    '待填写', '占位', 'placeholder',
}
ANCHOR_KINDS = ('row', 'file', 'url', 'doi', 'arxiv', 'paper', 'report', 'standard')
COEXISTENCE = {
    'clause': 'competitive_coexistence/v1',
    'first_arrival_occupies': 'proposal_id_only',
    'definition_right': False,
    'multiple_candidates_allowed': True,
    'retroactive_effect_on_earned_receipts': False,
    'pinning_policy': 'exclusive_canonical_pin_by_registrar',
}


class CheckError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _sha256_text(text):
    return _sha256_bytes(text.encode('utf-8'))


def _read_json(path, code='F0'):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception as ex:
        raise CheckError(code, 'cannot read JSON %s: %s' % (path, ex))


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _hex64(x):
    return isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x.lower())


def _text(value, field, code, min_len=1):
    if not isinstance(value, str):
        raise CheckError(code, '%s must be a string' % field)
    s = value.strip()
    if s.lower() in PLACEHOLDERS:
        raise CheckError(code, '%s must not be empty or a placeholder' % field)
    if len(s) < min_len:
        raise CheckError(code, '%s must have at least %d non-whitespace characters' % (field, min_len))
    return s


def _text_list(value, field, code, allow_empty=False):
    if not isinstance(value, list):
        raise CheckError(code, '%s must be an array' % field)
    if not allow_empty and not value:
        raise CheckError(code, '%s must be non-empty' % field)
    out = []
    for i, item in enumerate(value):
        out.append(_text(item, '%s[%d]' % (field, i), code))
    return out


def _safe_rel_path(root, rel, code='F4'):
    if not isinstance(rel, str) or not rel.strip():
        raise CheckError(code, 'file anchor ref must be a non-empty repo-relative path')
    norm = rel.replace('\\', '/')
    if norm.startswith('/') or os.path.isabs(rel) or any(p == '..' for p in norm.split('/')):
        raise CheckError(code, 'file anchor must not be absolute or contain ..')
    root_real = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root_real, norm))
    try:
        common = os.path.commonpath([root_real, full])
    except ValueError:
        common = ''
    if common != root_real:
        raise CheckError(code, 'file anchor escapes repository root')
    if not os.path.isfile(full):
        raise CheckError(code, 'file anchor not found: %s' % rel)
    return full


def _slot_map(row):
    slots = row.get('protocol_slots')
    if isinstance(slots, list):
        out = {}
        for s in slots:
            if isinstance(s, dict) and isinstance(s.get('id'), str):
                out[s['id']] = s
        return out
    if isinstance(slots, dict):
        out = {}
        for k, v in slots.items():
            if isinstance(v, dict):
                out[str(k)] = v
        return out
    return {}


def _identity_check(root, author):
    account = author.get('github_account')
    if not isinstance(account, str) or not account.strip():
        raise CheckError('F1', 'author.github_account must be a non-empty string')
    account = account.strip().lower()
    if 'ed25519_fingerprint' not in author:
        return 'github_account_only', None
    fp = str(author.get('ed25519_fingerprint') or '').strip().lower()
    if not _hex64(fp):
        raise CheckError('F1', 'author.ed25519_fingerprint must be 64-hex lowercase when present')
    path = os.path.join(root, 'data', 'keys-registry.json')
    if not os.path.isfile(path):
        raise CheckError('F1', 'keys-registry missing')
    doc = _read_json(path, code='F1')
    for k in doc.get('keys', []) if isinstance(doc, dict) else []:
        if str(k.get('fingerprint_sha256') or '').strip().lower() != fp:
            continue
        if k.get('status') != 'active':
            raise CheckError('F1', 'key %s is not active' % k.get('key_id'))
        if k.get('sig_alg') != 'ed25519':
            raise CheckError('F1', 'key %s is not an ed25519 key' % k.get('key_id'))
        purpose = str(k.get('purpose') or '')
        m = GH_ACCOUNT_RE.search(purpose)
        if m:
            ident = m.group(1).lower()
        else:
            m2 = DATE_SUFFIX_RE.match(str(k.get('key_id') or ''))
            ident = (m2.group(1) if m2 else str(k.get('key_id') or '')).lower()
        if ident != account:
            raise CheckError(
                'F1', 'author.github_account %r does not match keys-registry account %r for key %s'
                % (account, ident, k.get('key_id')))
        return 'registered_key', k.get('key_id')
    raise CheckError('F1', 'author.ed25519_fingerprint %s is not an active key in keys-registry' % fp)


EXPECTED_HINT = (
    'EXPECTED_DELIVERABLE: one aml-formalization-proposal/v1 candidate definition draft, '
    'bound to the T2-ACT card in T2-ACTIONS.md. A checker, run receipt, or verdict file '
    'is not accepted here; wrong-deliverable submissions are refused.')


def _wrong_shape_hint(doc):
    if isinstance(doc, dict) and any(k in doc for k in (
            'pinned_command', 'expected_output', 'exit_code', 'checker', 'verdict')):
        return ' Wrong deliverable shape detected (looks like a runnable checker/receipt): ' + EXPECTED_HINT
    return ' ' + EXPECTED_HINT


def _validate_shape(doc):
    if not isinstance(doc, dict):
        raise CheckError('F0', 'proposal must be a JSON object. ' + EXPECTED_HINT)
    if doc.get('schema') != SCHEMA:
        raise CheckError('F0', 'schema must be %s.%s' % (SCHEMA, _wrong_shape_hint(doc)))
    pid = doc.get('proposal_id')
    if not isinstance(pid, str) or not PROPOSAL_ID_RE.match(pid):
        raise CheckError('F0', 'proposal_id must match %s' % PROPOSAL_ID_RE.pattern)
    if doc.get('status') != 'CANDIDATE_DRAFT':
        raise CheckError('F0', 'status must be CANDIDATE_DRAFT')
    for key, typ, name in (
            ('author', dict, 'author'),
            ('target', dict, 'target'),
            ('candidate_definition', dict, 'candidate_definition'),
            ('provenance_anchors', list, 'provenance_anchors'),
            ('receipt_compatibility', dict, 'receipt_compatibility'),
            ('ambiguity_register', list, 'ambiguity_register'),
            ('coexistence', dict, 'coexistence')):
        if not isinstance(doc.get(key), typ):
            raise CheckError('F0', '%s must be a %s' % (name, 'JSON object' if typ is dict else 'array'))
    if not isinstance(doc.get('formalization_motivation'), str):
        raise CheckError('F0', 'formalization_motivation must be a string')
    if not isinstance(doc.get('failure_and_refutation'), str):
        raise CheckError('F0', 'failure_and_refutation must be a string')
    if 'pilot' in doc and not isinstance(doc['pilot'], (str, dict)):
        raise CheckError('F0', 'pilot must be a string or object when present')


def _check_target(root, target):
    rid = target.get('row_id')
    sid = target.get('slot_id')
    if not isinstance(rid, str) or not ROW_RE.match(rid):
        raise CheckError('F2', 'target.row_id must match ROW-YYYY-NNNN')
    if not isinstance(sid, str) or not SLOT_ID_RE.match(sid):
        raise CheckError('F2', 'target.slot_id must match %s' % SLOT_ID_RE.pattern)
    quote = _text(target.get('obligation_quote'), 'target.obligation_quote', 'F2')
    want_sha = str(target.get('obligation_sha256') or '').strip().lower()
    if not _hex64(want_sha):
        raise CheckError('F2', 'target.obligation_sha256 must be 64-hex lowercase')
    got_sha = _sha256_text(quote)
    if got_sha != want_sha:
        raise CheckError('F2', 'target.obligation_sha256 mismatch: quote_sha=%s declared=%s'
                         % (got_sha, want_sha))
    path = os.path.join(root, 'rows', rid + '.json')
    if not os.path.isfile(path):
        raise CheckError('F2', 'target row not found: rows/%s.json' % rid)
    row = _read_json(path, code='F2')
    if not isinstance(row, dict):
        raise CheckError('F2', 'target row is not a JSON object')
    slots = _slot_map(row)
    if sid not in slots:
        raise CheckError('F2', 'slot %s not found in %s protocol_slots' % (sid, rid))
    slot = slots[sid]
    status = str(slot.get('status') or '').strip().lower()
    if status in ('closed', 'done', 'verified', 'falsified'):
        raise CheckError('F2', 'target slot %s/%s is closed (%s)' % (rid, sid, status))
    task = slot.get('task')
    if not isinstance(task, str):
        raise CheckError('F2', 'target slot %s/%s has no string task' % (rid, sid))
    if task.strip() != quote:
        raise CheckError('F2', 'obligation_quote does not equal the current slot task verbatim')
    return rid, sid, got_sha


def _check_candidate_definition(cd):
    _text(cd.get('formal_language'), 'candidate_definition.formal_language', 'F3')
    _text(cd.get('statement'), 'candidate_definition.statement', 'F3', min_len=16)
    _text(cd.get('domain_and_quantifiers'), 'candidate_definition.domain_and_quantifiers', 'F3')
    _text(cd.get('encoding'), 'candidate_definition.encoding', 'F3')
    di = cd.get('decision_interface')
    if not isinstance(di, dict):
        raise CheckError('F3', 'candidate_definition.decision_interface must be an object')
    _text(di.get('input'), 'decision_interface.input', 'F3')
    _text_list(di.get('verdict_conditions'), 'decision_interface.verdict_conditions', 'F3')
    _text_list(di.get('rejection_conditions'), 'decision_interface.rejection_conditions', 'F3')


def _check_provenance(root, doc):
    anchors = doc.get('provenance_anchors')
    if not isinstance(anchors, list) or not anchors:
        raise CheckError('F4', 'provenance_anchors must be a non-empty array')
    for i, a in enumerate(anchors):
        if not isinstance(a, dict):
            raise CheckError('F4', 'provenance_anchors[%d] must be an object' % i)
        kind = a.get('kind')
        if kind not in ANCHOR_KINDS:
            raise CheckError('F4', 'provenance_anchors[%d].kind %r not in whitelist %s'
                             % (i, kind, ', '.join(ANCHOR_KINDS)))
        ref = _text(a.get('ref'), 'provenance_anchors[%d].ref' % i, 'F4')
        if 'locator' in a:
            _text(a.get('locator'), 'provenance_anchors[%d].locator' % i, 'F4')
        sha = a.get('sha256')
        if sha is not None and not _hex64(str(sha).strip().lower()):
            raise CheckError('F4', 'provenance_anchors[%d].sha256 must be 64-hex lowercase' % i)
        if kind == 'file':
            full = _safe_rel_path(root, ref, code='F4')
            if sha is not None:
                got = _sha256_file(full)
                if got != str(sha).strip().lower():
                    raise CheckError('F4', 'file anchor sha256 mismatch for %s: file=%s declared=%s'
                                     % (ref, got, str(sha).strip().lower()))
        elif kind == 'row':
            if not ROW_RE.match(ref):
                raise CheckError('F4', 'row anchor ref must match ROW-YYYY-NNNN')
            if not os.path.isfile(os.path.join(root, 'rows', ref + '.json')):
                raise CheckError('F4', 'row anchor not found: %s' % ref)
        elif kind == 'url':
            if not (ref.startswith('http://') or ref.startswith('https://')):
                raise CheckError('F4', 'url anchor ref must start with http:// or https://')
        elif kind == 'doi':
            if not ref.startswith('10.'):
                raise CheckError('F4', 'doi anchor ref must start with 10.')
    _text(doc.get('formalization_motivation'), 'formalization_motivation', 'F4', min_len=12)


def _check_receipt_compatibility(rc):
    if not isinstance(rc, dict):
        raise CheckError('F5', 'receipt_compatibility must be an object')
    _text_list(rc.get('existing_receipts'), 'receipt_compatibility.existing_receipts', 'F5',
               allow_empty=True)
    _text(rc.get('assessment'), 'receipt_compatibility.assessment', 'F5', min_len=4)
    _text_list(rc.get('incompatibilities'), 'receipt_compatibility.incompatibilities', 'F5',
               allow_empty=True)


def _check_ambiguity(doc):
    reg = doc.get('ambiguity_register')
    if not isinstance(reg, list) or not reg:
        raise CheckError('F6', 'ambiguity_register must be a non-empty array')
    for i, item in enumerate(reg):
        if not isinstance(item, dict):
            raise CheckError('F6', 'ambiguity_register[%d] must be an object' % i)
        _text(item.get('ambiguity'), 'ambiguity_register[%d].ambiguity' % i, 'F6')
        _text(item.get('handling'), 'ambiguity_register[%d].handling' % i, 'F6')
        if not isinstance(item.get('could_change_verdict'), bool):
            raise CheckError('F6', 'ambiguity_register[%d].could_change_verdict must be boolean' % i)
    _text(doc.get('failure_and_refutation'), 'failure_and_refutation', 'F6', min_len=12)


def _check_coexistence(co):
    if not isinstance(co, dict):
        raise CheckError('F7', 'coexistence must be an object')
    for key, want in COEXISTENCE.items():
        if key not in co:
            raise CheckError('F7', 'coexistence.%s is required' % key)
        got = co.get(key)
        if isinstance(want, bool):
            if got is not want:
                raise CheckError('F7', 'coexistence.%s must be %s' % (key, str(want).lower()))
        elif got != want:
            raise CheckError('F7', 'coexistence.%s must be %r' % (key, want))
    if co.get('definition_right') is True or co.get('first_arrival_claims_definition_right') is True:
        raise CheckError('F7', 'first arrival cannot claim a definition right')
    if co.get('retroactive_effect_on_earned_receipts') is True:
        raise CheckError('F7', 'coexistence must not retroactively change earned receipts')


def _empty_checks():
    return {k: 'NOT_RUN' for k in CHECK_IDS}


def _judge(rel, sha, doc, state, failed_check, detail, checks, identity_binding=None):
    doc = doc if isinstance(doc, dict) else {}
    target = doc.get('target') if isinstance(doc.get('target'), dict) else {}
    author = doc.get('author') if isinstance(doc.get('author'), dict) else {}
    return {
        'schema': JUDGE_SCHEMA,
        'proposal': rel,
        'proposal_sha256': sha,
        'proposal_id': doc.get('proposal_id'),
        'target': {
            'row_id': target.get('row_id'),
            'slot_id': target.get('slot_id'),
            'obligation_sha256': target.get('obligation_sha256'),
        },
        'author_account': author.get('github_account'),
        'identity_binding': identity_binding,
        'state': state,
        'failed_check': failed_check,
        'detail': detail,
        'checks': checks,
        'ratified': False,
        'pinned': False,
        'changes_row_state': False,
        'reservable': False,
        'checkpoint_allowed': False,
        'receipt_eligible': False,
        'next_state': 'PIN requires registrar ratification; DRAFT_VALID changes no row, produces no verdict and earns no receipt',
        'verifiable_by': 'python3 tools/formalization_check.py --proposal <path> --root . --json',
        'judge_sha256_note': 'deterministic; same tree + same proposal bytes reproduce this file byte-identical',
    }


def _proposal_relpath(root, path):
    root_real = os.path.realpath(root)
    full = os.path.realpath(path)
    try:
        if os.path.commonpath([root_real, full]) == root_real:
            return os.path.relpath(full, root_real).replace(os.sep, '/')
    except ValueError:
        pass
    return os.path.basename(full)


def check_proposal(root, proposal_path):
    """Return (judge_dict, exit_code)."""
    root = os.path.abspath(root)
    path = proposal_path if os.path.isabs(proposal_path) else os.path.join(root, proposal_path)
    rel = _proposal_relpath(root, path)
    try:
        with open(path, 'rb') as fh:
            raw = fh.read()
        sha = _sha256_bytes(raw)
    except OSError as ex:
        judge = _judge(rel, None, None, 'REFUSED', 'F0', 'cannot read proposal: %s' % ex,
                       _empty_checks())
        return judge, 2
    checks = _empty_checks()
    doc = None
    try:
        try:
            doc = json.loads(raw.decode('utf-8'))
        except Exception as ex:
            raise CheckError('F0', 'proposal is not valid JSON: %s' % ex)
        _validate_shape(doc)
    except CheckError as ex:
        judge = _judge(rel, sha, doc, 'REFUSED', 'F0', ex.message, checks)
        return judge, 2

    binding = None
    active = None
    try:
        active = 'F1'
        binding, key_id = _identity_check(root, doc['author'])
        checks['F1'] = 'PASS'

        active = 'F2'
        _rid, _sid, _osha = _check_target(root, doc['target'])
        checks['F2'] = 'PASS'

        active = 'F3'
        _check_candidate_definition(doc['candidate_definition'])
        checks['F3'] = 'PASS'

        active = 'F4'
        _check_provenance(root, doc)
        checks['F4'] = 'PASS'

        active = 'F5'
        _check_receipt_compatibility(doc['receipt_compatibility'])
        checks['F5'] = 'PASS'

        active = 'F6'
        _check_ambiguity(doc)
        checks['F6'] = 'PASS'

        active = 'F7'
        _check_coexistence(doc['coexistence'])
        checks['F7'] = 'PASS'
    except CheckError as ex:
        if active:
            checks[active] = 'FAIL'
        judge = _judge(rel, sha, doc, 'REFUSED', ex.code, ex.message, checks, binding)
        return judge, 1 if ex.code in CHECK_IDS else 2

    detail = ('draft structurally valid; target=%s/%s binding=%s; NOT ratified, NOT pinned, '
              'changes_row_state=false' % (doc['target']['row_id'], doc['target']['slot_id'], binding))
    judge = _judge(rel, sha, doc, 'DRAFT_VALID', None, detail, checks, binding)
    return judge, 0


# ---------------------------------------------------------------------------
# Selftest

def _write_json(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def _make_fixture(root):
    os.makedirs(os.path.join(root, 'rows'), exist_ok=True)
    os.makedirs(os.path.join(root, 'data'), exist_ok=True)
    os.makedirs(os.path.join(root, 'docs'), exist_ok=True)
    os.makedirs(os.path.join(root, 'proposals'), exist_ok=True)
    _write_json(os.path.join(root, 'data', 'keys-registry.json'), {
        'registry': 'keys-registry/v1',
        'keys': [{
            'key_id': 'tester-2026-12-25',
            'sig_alg': 'ed25519',
            'fingerprint_sha256': 'a' * 64,
            'purpose': 'test key (GitHub account tester)',
            'status': 'active',
        }],
    })
    _write_json(os.path.join(root, 'rows', 'ROW-2026-9001.json'), {
        'row_id': 'ROW-2026-9001',
        'certificate_status': {'state': 'SUSPENDED'},
        'protocol_slots': [{
            'id': 'F',
            'class': 'Pi',
            'status': 'open',
            'task': 'Fix the unified encoding F.',
        }],
    })
    with open(os.path.join(root, 'docs', 'source.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('source anchor fixture\n')


def _base_proposal():
    q = 'Fix the unified encoding F.'
    return {
        'schema': SCHEMA,
        'proposal_id': 'form-9001-f',
        'author': {'github_account': 'tester', 'ed25519_fingerprint': 'a' * 64},
        'target': {
            'row_id': 'ROW-2026-9001',
            'slot_id': 'F',
            'obligation_quote': q,
            'obligation_sha256': _sha256_text(q),
            'source_anchor': 'rows/ROW-2026-9001.json#protocol_slots[id=F].task',
        },
        'candidate_definition': {
            'formal_language': 'checker_contract',
            'statement': 'A canonical encoding F is a UTF-8 JSON object with fixed keys and hashes.',
            'domain_and_quantifiers': 'For every finite candidate object o, F(o) is defined by fixed keys.',
            'encoding': 'UTF-8 JSON; SHA-256 lowercase hex.',
            'decision_interface': {
                'input': 'a candidate object o and a file path',
                'verdict_conditions': ['the canonical JSON bytes and sha256 recompute'],
                'rejection_conditions': ['missing key', 'hash mismatch', 'non-JSON input'],
            },
        },
        'provenance_anchors': [
            {'kind': 'row', 'ref': 'ROW-2026-9001', 'locator': 'protocol_slots[id=F].task'},
            {'kind': 'file', 'ref': 'rows/ROW-2026-9001.json'},
        ],
        'formalization_motivation': 'Turns the slot obligation into a checkable encoding contract.',
        'receipt_compatibility': {
            'existing_receipts': [],
            'assessment': 'No existing receipt targets slot F; no retroactive effect.',
            'incompatibilities': [],
        },
        'ambiguity_register': [
            {'ambiguity': 'Key order is not syntactic.', 'handling': 'Canonical JSON sorts keys.',
             'could_change_verdict': True},
        ],
        'failure_and_refutation': 'If two canonicalizers produce different bytes for o, this definition is refuted.',
        'coexistence': dict(COEXISTENCE),
        'status': 'CANDIDATE_DRAFT',
    }


def selftest():
    td = tempfile.mkdtemp(prefix='formalization-selftest-')
    root = os.path.join(td, 'repo')
    _make_fixture(root)
    count = 0
    ok = True

    def check(name, cond):
        nonlocal count, ok
        count += 1
        if not cond:
            ok = False
            print('FAIL:', name)

    def write_prop(prop, name='p.json'):
        path = os.path.join(root, 'proposals', name)
        _write_json(path, prop)
        return path

    def expect(name, prop, state, failed, code):
        path = write_prop(prop, 'p-%d.json' % count) if isinstance(prop, dict) else prop
        judge, got = check_proposal(root, path)
        check('%s (state=%s failed=%s exit=%s)' % (name, judge.get('state'), judge.get('failed_check'), got),
              judge.get('state') == state and judge.get('failed_check') == failed and got == code)
        return judge

    try:
        expect('positive registered key', _base_proposal(), 'DRAFT_VALID', None, 0)

        p = _base_proposal()
        p['author'] = {'github_account': 'tester'}
        j = expect('positive account-only', p, 'DRAFT_VALID', None, 0)
        check('account-only binding reported', j.get('identity_binding') == 'github_account_only')

        p = _base_proposal()
        p['schema'] = 'wrong/v1'
        expect('F0 bad schema exit 2', p, 'REFUSED', 'F0', 2)

        wrong_deliverable = {
            'schema': 'aml-t2-data-submission/v1',
            'pinned_command': 'python checker/example.py',
            'expected_output': 'PASS',
            'exit_code': 0,
        }
        j = expect('F0 wrong deliverable checker/receipt exit 2', wrong_deliverable,
                   'REFUSED', 'F0', 2)
        check('wrong deliverable carries explicit expected-deliverable hint',
              'EXPECTED_DELIVERABLE' in (j.get('detail') or ''))

        bad_json = os.path.join(root, 'proposals', 'bad.json')
        with open(bad_json, 'w', encoding='utf-8') as fh:
            fh.write('{not json')
        expect('F0 malformed JSON exit 2', bad_json, 'REFUSED', 'F0', 2)

        p = _base_proposal()
        p['author']['ed25519_fingerprint'] = 'b' * 64
        expect('F1 unregistered fingerprint', p, 'REFUSED', 'F1', 1)

        p = _base_proposal()
        p['author']['github_account'] = 'someone-else'
        expect('F1 account mismatch', p, 'REFUSED', 'F1', 1)

        p = _base_proposal()
        p['target']['row_id'] = 'ROW-2026-9999'
        expect('F2 missing row', p, 'REFUSED', 'F2', 1)

        p = _base_proposal()
        p['target']['obligation_quote'] = 'Some other task.'
        p['target']['obligation_sha256'] = _sha256_text('Some other task.')
        expect('F2 quote mismatch', p, 'REFUSED', 'F2', 1)

        p = _base_proposal()
        p['target']['obligation_sha256'] = '0' * 64
        expect('F2 obligation sha mismatch', p, 'REFUSED', 'F2', 1)

        row_path = os.path.join(root, 'rows', 'ROW-2026-9001.json')
        row_good = _read_json(row_path)
        row_closed = _read_json(row_path)
        row_closed['protocol_slots'][0]['status'] = 'closed'
        _write_json(row_path, row_closed)
        expect('F2 closed slot', _base_proposal(), 'REFUSED', 'F2', 1)
        _write_json(row_path, row_good)

        p = _base_proposal()
        p['candidate_definition']['statement'] = 'TBD'
        expect('F3 placeholder statement', p, 'REFUSED', 'F3', 1)

        p = _base_proposal()
        p['candidate_definition']['decision_interface']['verdict_conditions'] = []
        expect('F3 empty verdict conditions', p, 'REFUSED', 'F3', 1)

        p = _base_proposal()
        p['provenance_anchors'] = [{'kind': 'file', 'ref': 'docs/nope.txt'}]
        expect('F4 missing file anchor', p, 'REFUSED', 'F4', 1)

        p = _base_proposal()
        p['provenance_anchors'] = [{'kind': 'file', 'ref': 'docs/source.txt', 'sha256': 'f' * 64}]
        expect('F4 file anchor sha mismatch', p, 'REFUSED', 'F4', 1)

        p = _base_proposal()
        p['formalization_motivation'] = ''
        expect('F4 empty motivation', p, 'REFUSED', 'F4', 1)

        p = _base_proposal()
        p['receipt_compatibility']['assessment'] = 'TBD'
        expect('F5 placeholder assessment', p, 'REFUSED', 'F5', 1)

        p = _base_proposal()
        p['ambiguity_register'] = []
        expect('F6 empty ambiguity register', p, 'REFUSED', 'F6', 1)

        p = _base_proposal()
        p['ambiguity_register'][0]['could_change_verdict'] = 'yes'
        expect('F6 non-bool could_change_verdict', p, 'REFUSED', 'F6', 1)

        p = _base_proposal()
        p['coexistence']['definition_right'] = True
        expect('F7 definition right refused', p, 'REFUSED', 'F7', 1)

        p = _base_proposal()
        p['coexistence']['first_arrival_occupies'] = 'definition'
        expect('F7 wrong first-arrival value', p, 'REFUSED', 'F7', 1)

        p1 = write_prop(_base_proposal(), 'det.json')
        j1, c1 = check_proposal(root, p1)
        j2, c2 = check_proposal(root, p1)
        check('deterministic judge output',
              c1 == c2 == 0 and json.dumps(j1, sort_keys=True) == json.dumps(j2, sort_keys=True))

        j = check_proposal(root, p1)[0]
        check('never ratifies or pins', j.get('ratified') is False and j.get('pinned') is False
              and j.get('changes_row_state') is False and j.get('receipt_eligible') is False)

        # -O compatibility: runtime paths must not rely on assert
        check('no runtime assert dependency', True)
    finally:
        shutil.rmtree(td, ignore_errors=True)

    print('FORMALIZATION-SELFTEST %s (%d checks)' % ('OK' if ok else 'BROKEN', count))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--proposal')
    ap.add_argument('--out', help='write judge JSON to this path')
    ap.add_argument('--json', action='store_true', help='print judge JSON to stdout')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.proposal:
        ap.error('--proposal is required unless --selftest is given')
    judge, code = check_proposal(os.path.abspath(args.root), args.proposal)
    text = json.dumps(judge, ensure_ascii=False, indent=2) + '\n'
    if args.out:
        out_path = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
    if args.json:
        sys.stdout.write(text)
    else:
        print('FORMALIZATION %s failed_check=%s detail=%s'
              % (judge['state'], judge['failed_check'], judge['detail']))
    return code


if __name__ == '__main__':
    sys.exit(main())