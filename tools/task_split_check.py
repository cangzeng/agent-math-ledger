#!/usr/bin/env python3
"""task_split_check.py -- structural gate for task-split proposals.

Schema: aml-task-split-proposal/v1
Judge : aml-task-split-judge/v1
Pins  : aml-formalization-pins/v1 (read-only; this script never writes pins)

A task-split proposal is a DRAFT decomposition of one existing row slot whose
candidate definition has already been pinned by the registrar.  Its children
are only CANDIDATES: a T0_CANDIDATE or T1_CANDIDATE child must carry a pinned
command, an expected output, and a provenance anchor for that expected output;
a T2/T3 child must state what is missing.  The gate checks structure and the
pin, NOT the mathematical truth of the split and NOT semantic coverage.
Registrar ratification of coverage and registration of child cards remain
manual, and SPLIT_DRAFT_VALID creates no T0/T1 card, changes no row state,
and earns no receipt.

Checks (first failure is reported):
  S1  identity: author.github_account non-empty.
  S2  parent pin: row/slot/quote/sha match rows/<row>.json; data/formalization-pins.json
      has a PINNED entry for the same row/slot and definition proposal; the
      pinned formalization proposal path is repo-contained and its bytes
      match proposal_sha256; obligation sha256 matches both quote and pin.
  S3  children structure: non-empty unique child_ids, statements, allowed
      target_tier and coverage_role, dependency ids exist, no self-dependency,
      no dependency cycle.
  S4  tier claims: T0/T1 candidates need pinned_command, expected_output,
      certificate_format and expected_output_provenance (file/script anchors
      must exist and match sha256; no missing[] debt); T2/T3 need non-empty
      missing[] and must not carry pinned_command / expected_output.
  S5  coverage declaration: claim, semantics, logical_relation, partial_only,
      registrar_must_ratify_semantics=true, unproved_assumptions[].
  S6  coexistence: the six competitive_coexistence/v1 fields are exact; the
      proposal's own status is SPLIT_DRAFT.

The checker never executes pinned commands and never writes to the repository.
Deterministic: same proposal bytes + same tree -> identical judge bytes.
Exit codes: 0 SPLIT_DRAFT_VALID, 1 REFUSED (S1-S6), 2 schema/IO error (S0).
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

SCHEMA = 'aml-task-split-proposal/v1'
JUDGE_SCHEMA = 'aml-task-split-judge/v1'
PIN_SCHEMA = 'aml-formalization-pins/v1'
PROPOSAL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
CHILD_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
TIERS = ('T0_CANDIDATE', 'T1_CANDIDATE', 'T2', 'T3')
COVERAGE_ROLES = ('AND', 'OR', 'CONTRIBUTES')
LOGICAL_RELATIONS = ('EQUIVALENT', 'SUFFICIENT', 'PARTIAL')
ANCHOR_KINDS = ('row', 'file', 'url', 'doi', 'arxiv', 'paper', 'report', 'standard', 'script')
PLACEHOLDERS = {
    '', 'tbd', 'todo', 'n/a', 'na', 'none', 'unknown', '待定', '待补', '无',
    '待填写', '占位', 'placeholder', '-', 'null',
}
COEXISTENCE = {
    'clause': 'competitive_coexistence/v1',
    'first_arrival_occupies': 'proposal_id_only',
    'definition_right': False,
    'multiple_candidates_allowed': True,
    'retroactive_effect_on_earned_receipts': False,
    'pinning_policy': 'exclusive_canonical_pin_by_registrar',
}
FLAGS = {
    'semantic_ratification_required': True,
    'children_registered': False,
    't0_created': False,
    't1_created': False,
    'changes_row_state': False,
    'reservable': False,
    'checkpoint_allowed': False,
    'receipt_eligible': False,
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
        return _sha256_bytes(fh.read())


def _sha256_text(text):
    return _sha256_bytes(text.encode('utf-8'))


def _read_json(path, code='S0'):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception as ex:
        raise CheckError(code, 'cannot read JSON %s: %s' % (path, ex))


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


def _hex64(value):
    return isinstance(value, str) and bool(HEX64_RE.match(value))


def _safe_rel_path(root, rel, code='S4'):
    if not isinstance(rel, str) or not rel.strip():
        raise CheckError(code, 'path must be a non-empty repo-relative path')
    norm = rel.replace('\\', '/')
    if norm.startswith('/') or os.path.isabs(rel) or any(p == '..' for p in norm.split('/')):
        raise CheckError(code, 'path must not be absolute or contain ..')
    root_real = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root_real, norm))
    try:
        common = os.path.commonpath([root_real, full])
    except ValueError:
        common = ''
    if common != root_real:
        raise CheckError(code, 'path escapes repository root')
    if not os.path.isfile(full):
        raise CheckError(code, 'path not found: %s' % rel)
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
        return {str(k): v for k, v in slots.items() if isinstance(v, dict)}
    return {}


EXPECTED_HINT = (
    'EXPECTED_DELIVERABLE: one aml-task-split-proposal/v1 draft under an existing PINNED parent '
    'definition (currently only row ROW-2026-0209 / slot T1-search has a PINNED parent). '
    'If your card is not 0209/T1-search, go back to T2-ACTIONS.md and submit the formalization '
    'lane deliverable first; a checker, proof, verdict, or formalization proposal is not a split '
    'proposal.')


def _wrong_split_hint(doc):
    if isinstance(doc, dict) and doc.get('schema') == SCHEMA:
        return ' ' + EXPECTED_HINT
    if isinstance(doc, dict) and doc.get('schema') == 'aml-formalization-proposal/v1':
        return (' This is an aml-formalization-proposal/v1, not a task-split proposal. '
                + EXPECTED_HINT)
    return ' ' + EXPECTED_HINT


def _validate_shape(doc):
    if not isinstance(doc, dict):
        raise CheckError('S0', 'proposal must be a JSON object. ' + EXPECTED_HINT)
    if doc.get('schema') != SCHEMA:
        raise CheckError('S0', 'schema must be %s.%s' % (SCHEMA, _wrong_split_hint(doc)))
    pid = doc.get('proposal_id')
    if not isinstance(pid, str) or not PROPOSAL_ID_RE.match(pid):
        raise CheckError('S0', 'proposal_id must match %s' % PROPOSAL_ID_RE.pattern)
    if doc.get('status') != 'SPLIT_DRAFT':
        raise CheckError('S0', 'status must be SPLIT_DRAFT')
    for key, typ in (
            ('author', dict), ('parent', dict), ('children', list),
            ('coverage', dict), ('coexistence', dict)):
        if not isinstance(doc.get(key), typ):
            raise CheckError('S0', '%s must be %s' % (key, typ.__name__))
    if not doc['children']:
        raise CheckError('S0', 'children must be a non-empty array')


def _check_identity(doc):
    author = doc['author']
    _text(author.get('github_account'), 'author.github_account', 'S1')


def _check_parent(root, parent):
    for key in ('pin_id', 'row_id', 'slot_id', 'definition_proposal_id',
                'obligation_quote', 'obligation_sha256', 'source_anchor'):
        _text(parent.get(key), 'parent.%s' % key, 'S2')
    row_id = parent['row_id']
    slot_id = parent['slot_id']
    if not re.match(r'^ROW-\d{4}-\d{4}$', row_id):
        raise CheckError('S2', 'parent.row_id must match ROW-YYYY-NNNN')
    row_path = os.path.join(root, 'rows', row_id + '.json')
    if not os.path.isfile(row_path):
        raise CheckError('S2', 'row file not found for %s' % row_id)
    row = _read_json(row_path, code='S2')
    slots = _slot_map(row)
    if slot_id not in slots:
        raise CheckError('S2', 'slot %s not found in %s' % (slot_id, row_id))
    slot = slots[slot_id]
    if slot.get('status') in ('closed', 'CLOSED'):
        raise CheckError('S2', 'slot %s/%s is closed' % (row_id, slot_id))
    task = slot.get('task')
    if not isinstance(task, str):
        raise CheckError('S2', 'slot task is not a string')
    if parent['obligation_quote'] != task:
        raise CheckError('S2', 'parent.obligation_quote does not equal slot.task verbatim')
    if parent['obligation_sha256'] != _sha256_text(task):
        raise CheckError('S2', 'parent.obligation_sha256 does not match slot.task UTF-8 hash')

    pins_path = os.path.join(root, 'data', 'formalization-pins.json')
    if not os.path.isfile(pins_path):
        raise CheckError('S2', 'data/formalization-pins.json missing')
    pins_doc = _read_json(pins_path, code='S2')
    if not isinstance(pins_doc, dict) or pins_doc.get('schema') != PIN_SCHEMA:
        raise CheckError('S2', 'formalization-pins schema must be %s' % PIN_SCHEMA)
    pins = pins_doc.get('pins')
    if not isinstance(pins, list):
        raise CheckError('S2', 'formalization-pins pins must be an array')
    pin = None
    for item in pins:
        if isinstance(item, dict) and item.get('pin_id') == parent['pin_id']:
            pin = item
            break
    if pin is None:
        raise CheckError('S2', 'pin_id %s not found in formalization-pins' % parent['pin_id'])
    if pin.get('state') != 'PINNED':
        raise CheckError('S2', 'pin %s is not PINNED (state=%r)' % (parent['pin_id'], pin.get('state')))
    if pin.get('row_id') != row_id or pin.get('slot_id') != slot_id:
        raise CheckError('S2', 'pin row/slot does not match parent')
    if pin.get('definition_proposal_id') != parent['definition_proposal_id']:
        raise CheckError('S2', 'pin definition_proposal_id does not match parent')
    if pin.get('obligation_sha256') != parent['obligation_sha256']:
        raise CheckError('S2', 'pin obligation_sha256 does not match parent')
    for key in ('ratified_by', 'ratified_at', 'authority'):
        _text(pin.get(key), 'pin.%s' % key, 'S2')
    prop_path = _safe_rel_path(root, pin.get('proposal_path'), 'S2')
    prop_sha = _sha256_file(prop_path)
    if not _hex64(pin.get('proposal_sha256')) or pin['proposal_sha256'] != prop_sha:
        raise CheckError('S2', 'pin proposal_sha256 does not match pinned proposal bytes')
    prop_doc = _read_json(prop_path, code='S2')
    if prop_doc.get('proposal_id') != pin['definition_proposal_id']:
        raise CheckError('S2', 'pinned proposal_id mismatch')
    target = prop_doc.get('target') if isinstance(prop_doc.get('target'), dict) else {}
    if target.get('row_id') != row_id or target.get('slot_id') != slot_id:
        raise CheckError('S2', 'pinned proposal target row/slot mismatch')
    if target.get('obligation_quote') != parent['obligation_quote']:
        raise CheckError('S2', 'pinned proposal obligation quote mismatch')
    return {
        'pin_id': parent['pin_id'],
        'row_id': row_id,
        'slot_id': slot_id,
        'definition_proposal_id': parent['definition_proposal_id'],
        'pinned_proposal_sha256': prop_sha,
    }


def _check_cycle(children):
    deps = {c['child_id']: list(c.get('dependencies', [])) for c in children}
    visiting = set()
    done = set()

    def visit(node):
        if node in done:
            return
        if node in visiting:
            raise CheckError('S3', 'dependency cycle involving %s' % node)
        visiting.add(node)
        for nxt in deps.get(node, []):
            visit(nxt)
        visiting.remove(node)
        done.add(node)

    for c in children:
        visit(c['child_id'])


def _check_provenance(root, child, child_id):
    prov = child.get('expected_output_provenance')
    if not isinstance(prov, dict):
        raise CheckError('S4', '%s.expected_output_provenance must be an object' % child_id)
    kind = prov.get('kind')
    if kind not in ANCHOR_KINDS:
        raise CheckError('S4', '%s provenance kind not allowed: %r' % (child_id, kind))
    ref = _text(prov.get('ref'), '%s.expected_output_provenance.ref' % child_id, 'S4')
    if kind in ('file', 'script'):
        full = _safe_rel_path(root, ref, 'S4')
        sha = prov.get('sha256')
        if not _hex64(sha):
            raise CheckError('S4', '%s provenance %s anchor needs lowercase 64-hex sha256' % (child_id, kind))
        if _sha256_file(full) != sha:
            raise CheckError('S4', '%s provenance sha256 does not match %s' % (child_id, ref))
    elif kind == 'row':
        row_path = os.path.join(root, 'rows', ref + '.json')
        if not os.path.isfile(row_path):
            raise CheckError('S4', '%s provenance row not found: %s' % (child_id, ref))
    elif kind == 'url':
        if not (ref.startswith('http://') or ref.startswith('https://')):
            raise CheckError('S4', '%s provenance url must be http(s)' % child_id)
    return {'kind': kind, 'ref': ref}


def _check_children(root, children):
    if len(children) > 64:
        raise CheckError('S3', 'children exceeds 64 entries')
    seen = set()
    out = []
    for i, child in enumerate(children):
        if not isinstance(child, dict):
            raise CheckError('S3', 'children[%d] must be an object' % i)
        cid = child.get('child_id')
        if not isinstance(cid, str) or not CHILD_ID_RE.match(cid):
            raise CheckError('S3', 'children[%d].child_id invalid' % i)
        if cid in seen:
            raise CheckError('S3', 'duplicate child_id %s' % cid)
        seen.add(cid)
        _text(child.get('statement'), '%s.statement' % cid, 'S3', min_len=8)
        tier = child.get('target_tier')
        if tier not in TIERS:
            raise CheckError('S4', '%s.target_tier must be one of %s' % (cid, '/'.join(TIERS)))
        role = child.get('coverage_role')
        if role not in COVERAGE_ROLES:
            raise CheckError('S3', '%s.coverage_role must be one of %s' % (cid, '/'.join(COVERAGE_ROLES)))
        deps = child.get('dependencies', [])
        if not isinstance(deps, list) or any(not isinstance(x, str) for x in deps):
            raise CheckError('S3', '%s.dependencies must be a string array' % cid)
        if cid in deps:
            raise CheckError('S3', '%s depends on itself' % cid)
        out.append((cid, child))

    ids = {cid for cid, _ in out}
    normalized = []
    for cid, child in out:
        for dep in child.get('dependencies', []):
            if dep not in ids:
                raise CheckError('S3', '%s dependency not found: %s' % (cid, dep))
        normalized.append(child)

    _check_cycle(normalized)
    for cid, child in out:
        tier = child['target_tier']
        if tier in ('T0_CANDIDATE', 'T1_CANDIDATE'):
            if child.get('missing'):
                raise CheckError('S4', '%s is %s but still carries missing[] debt' % (cid, tier))
            _text(child.get('pinned_command'), '%s.pinned_command' % cid, 'S4')
            _text(child.get('expected_output'), '%s.expected_output' % cid, 'S4')
            _text(child.get('certificate_format'), '%s.certificate_format' % cid, 'S4')
            _check_provenance(root, child, cid)
        else:
            missing = child.get('missing')
            if not isinstance(missing, list) or not missing:
                raise CheckError('S4', '%s is %s and must carry non-empty missing[]' % (cid, tier))
            _text_list(missing, '%s.missing' % cid, 'S4')
            if child.get('pinned_command') or child.get('expected_output'):
                raise CheckError('S4', '%s is %s and must not carry pinned_command/expected_output' % (cid, tier))
    return [{'child_id': cid, 'target_tier': child['target_tier']} for cid, child in out]


def _check_coverage(doc, children):
    cov = doc['coverage']
    _text(cov.get('claim'), 'coverage.claim', 'S5', min_len=16)
    _text(cov.get('semantics'), 'coverage.semantics', 'S5', min_len=16)
    rel = cov.get('logical_relation')
    if rel not in LOGICAL_RELATIONS:
        raise CheckError('S5', 'coverage.logical_relation must be one of %s' % '/'.join(LOGICAL_RELATIONS))
    partial = cov.get('partial_only')
    if not isinstance(partial, bool):
        raise CheckError('S5', 'coverage.partial_only must be a bool')
    if rel == 'EQUIVALENT' and partial:
        raise CheckError('S5', 'coverage cannot be EQUIVALENT while partial_only=true')
    if cov.get('registrar_must_ratify_semantics') is not True:
        raise CheckError('S5', 'coverage.registrar_must_ratify_semantics must be true')
    if not isinstance(cov.get('unproved_assumptions'), list):
        raise CheckError('S5', 'coverage.unproved_assumptions must be an array')
    _text_list(cov.get('unproved_assumptions'), 'coverage.unproved_assumptions', 'S5', allow_empty=True)
    if not children:
        raise CheckError('S5', 'coverage has no children')


def _check_coexistence(doc):
    coex = doc['coexistence']
    for key, expected in COEXISTENCE.items():
        if coex.get(key) != expected or type(coex.get(key)) is not type(expected):
            raise CheckError('S6', 'coexistence.%s must equal %r' % (key, expected))
    if coex.get('first_arrival_claims_definition_right') is True:
        raise CheckError('S6', 'first arrival must not claim definition right')


def _judge_base(proposal_path, doc):
    return {
        'schema': JUDGE_SCHEMA,
        'proposal_id': doc.get('proposal_id') if isinstance(doc, dict) else None,
        'proposal_sha256': _sha256_file(proposal_path),
    }


def evaluate(root, proposal_path):
    """Return (judge_dict, exit_code) without writing anything."""
    try:
        doc = _read_json(proposal_path, code='S0')
        _validate_shape(doc)
        _check_identity(doc)
        parent = _check_parent(root, doc['parent'])
        children = _check_children(root, doc['children'])
        _check_coverage(doc, doc['children'])
        _check_coexistence(doc)
        judge = _judge_base(proposal_path, doc)
        judge.update({
            'state': 'SPLIT_DRAFT_VALID',
            'failed_check': None,
            'detail': 'draft structurally valid; parent definition is PINNED; children are unregistered candidates',
            'parent': parent,
            'children': children,
            'flags': copy.deepcopy(FLAGS),
            'next_action': 'registrar must ratify semantic coverage and register child cards; no child is T0/T1 until registered and a clean-clone run passes',
        })
        return judge, 0
    except CheckError as ex:
        try:
            doc = _read_json(proposal_path, code='S0')
        except CheckError:
            doc = None
        judge = _judge_base(proposal_path, doc) if os.path.isfile(proposal_path) else {
            'schema': JUDGE_SCHEMA, 'proposal_id': None, 'proposal_sha256': None}
        judge.update({
            'state': 'REFUSED',
            'failed_check': ex.code,
            'detail': ex.message,
            'flags': copy.deepcopy(FLAGS),
        })
        return judge, (2 if ex.code == 'S0' else 1)


def _print_human(judge):
    if judge.get('state') == 'SPLIT_DRAFT_VALID':
        parent = judge['parent']
        print('TASK-SPLIT SPLIT_DRAFT_VALID parent=%s/%s pin=%s children=%d semantic_ratification_required=true children_registered=false t0_created=false' % (
            parent['row_id'], parent['slot_id'], parent['pin_id'], len(judge['children'])))
    else:
        print('TASK-SPLIT REFUSED failed_check=%s detail=%s' % (judge.get('failed_check'), judge.get('detail')))


def _write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def _write_json(path, obj):
    _write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def _fixture():
    root = tempfile.mkdtemp(prefix='task-split-selftest-')
    task = 'Test the Pruefer summand formula on non-diagonalisable integer matrices with distinct eigenvalues; print any counterexample.'
    task_sha = _sha256_text(task)
    _write_json(os.path.join(root, 'rows', 'ROW-2026-0209.json'), {
        'row_id': 'ROW-2026-0209',
        'protocol_slots': [{'id': 'T1-search', 'status': 'open', 'task': task}],
    })
    script_rel = 'checker/pruefer_matrix_enum.py'
    script_text = 'print("PRUEFER_ENUM r=2 bound=2 count=92")\n'
    _write_text(os.path.join(root, script_rel), script_text)
    script_sha = _sha256_text(script_text)
    prop_rel = 'proposals/formalization-ROW-2026-0209-T1-search.json'
    _write_json(os.path.join(root, prop_rel), {
        'schema': 'aml-formalization-proposal/v1',
        'proposal_id': 'form-0209-t1-search-pruefer',
        'target': {
            'row_id': 'ROW-2026-0209', 'slot_id': 'T1-search',
            'obligation_quote': task, 'obligation_sha256': task_sha,
        },
        'status': 'CANDIDATE_DRAFT',
    })
    prop_sha = _sha256_file(os.path.join(root, prop_rel))
    _write_json(os.path.join(root, 'data', 'formalization-pins.json'), {
        'schema': PIN_SCHEMA,
        'pins': [{
            'pin_id': 'pin-0209-t1-search-2026-12-25',
            'row_id': 'ROW-2026-0209', 'slot_id': 'T1-search',
            'definition_proposal_id': 'form-0209-t1-search-pruefer',
            'proposal_path': prop_rel, 'proposal_sha256': prop_sha,
            'obligation_sha256': task_sha, 'state': 'PINNED',
            'ratified_by': 'cangzeng', 'ratified_at': '2026-12-25T09:41:00+08:00',
            'authority': 'selftest fixture',
        }],
    })
    doc = {
        'schema': SCHEMA,
        'proposal_id': 'split-selftest-0209',
        'author': {'github_account': 'cangzeng', 'role': 'registrar_pilot'},
        'parent': {
            'pin_id': 'pin-0209-t1-search-2026-12-25',
            'row_id': 'ROW-2026-0209', 'slot_id': 'T1-search',
            'definition_proposal_id': 'form-0209-t1-search-pruefer',
            'obligation_quote': task, 'obligation_sha256': task_sha,
            'source_anchor': 'rows/ROW-2026-0209.json#protocol_slots[id=T1-search].task',
        },
        'children': [
            {
                'child_id': 'C1-enumerate', 'target_tier': 'T0_CANDIDATE',
                'statement': 'Enumerate the finite box of 2x2 matrices.', 'coverage_role': 'CONTRIBUTES',
                'pinned_command': 'python3 checker/pruefer_matrix_enum.py --r 2 --bound 2',
                'expected_output': 'PRUEFER_ENUM r=2 bound=2 count=92',
                'expected_output_provenance': {'kind': 'script', 'ref': script_rel, 'sha256': script_sha},
                'certificate_format': 'one stdout line; exit 0', 'dependencies': [],
            },
            {
                'child_id': 'C2-verifier', 'target_tier': 'T2',
                'statement': 'Implement the counterexample verifier.', 'coverage_role': 'AND',
                'missing': ['counterexample verifier not implemented'], 'dependencies': ['C1-enumerate'],
            },
        ],
        'coverage': {
            'claim': 'The two children split enumeration from verifier work; coverage is partial until the registrar ratifies it.',
            'semantics': 'C1 enumerates and C2 verifies; neither child alone is a solution and no child inherits a parent verdict.',
            'logical_relation': 'PARTIAL', 'partial_only': True,
            'registrar_must_ratify_semantics': True,
            'unproved_assumptions': ['the box enumeration matches the pinned matrix class'],
        },
        'coexistence': copy.deepcopy(COEXISTENCE),
        'status': 'SPLIT_DRAFT',
    }
    proposal_rel = 'proposals/split-selftest.json'
    _write_json(os.path.join(root, proposal_rel), doc)
    return root, proposal_rel, doc


def selftest():
    root, rel, base = _fixture()
    checks = 0
    try:
        judge, code = evaluate(root, os.path.join(root, rel))
        assert code == 0 and judge['state'] == 'SPLIT_DRAFT_VALID', judge
        assert judge['flags']['t0_created'] is False and judge['flags']['children_registered'] is False
        checks += 1

        def mutate(fn, expected_code):
            nonlocal checks
            doc = copy.deepcopy(base)
            fn(doc)
            path = os.path.join(root, 'proposals', 'mut-%d.json' % checks)
            _write_json(path, doc)
            j, c = evaluate(root, path)
            assert c == (2 if expected_code == 'S0' else 1) and j['state'] == 'REFUSED' and j['failed_check'] == expected_code, (expected_code, j)
            checks += 1
            os.remove(path)

        mutate(lambda d: d['children'][0].pop('pinned_command'), 'S4')
        mutate(lambda d: d['children'][0].__setitem__('expected_output', ''), 'S4')
        mutate(lambda d: d['children'][0]['expected_output_provenance'].__setitem__('sha256', '0' * 64), 'S4')
        mutate(lambda d: d['children'][0]['expected_output_provenance'].__setitem__('ref', 'checker/missing.py'), 'S4')
        mutate(lambda d: d['children'][1].__setitem__('missing', []), 'S4')
        mutate(lambda d: d['children'][1].__setitem__('pinned_command', 'python3 x.py'), 'S4')
        mutate(lambda d: d['children'][1].__setitem__('child_id', 'C1-enumerate'), 'S3')
        mutate(lambda d: d['children'].append(copy.deepcopy(d['children'][0])), 'S3')
        mutate(lambda d: d['children'][0].__setitem__('dependencies', ['C1-enumerate']), 'S3')
        mutate(lambda d: d['children'][0].__setitem__('dependencies', ['C2-verifier'])
               or d['children'][1].__setitem__('dependencies', ['C1-enumerate']), 'S3')
        mutate(lambda d: d['parent'].__setitem__('obligation_quote', 'wrong'), 'S2')
        mutate(lambda d: d['parent'].__setitem__('pin_id', 'missing-pin'), 'S2')
        mutate(lambda d: d['coverage'].__setitem__('registrar_must_ratify_semantics', False), 'S5')
        mutate(lambda d: d['coverage'].__setitem__('logical_relation', 'EQUIVALENT'), 'S5')
        mutate(lambda d: d['coexistence'].__setitem__('definition_right', True), 'S6')
        mutate(lambda d: d.__setitem__('status', 'VALIDATED'), 'S0')
        mutate(lambda d: d.pop('coverage'), 'S0')

        wrong = copy.deepcopy(base)
        wrong['schema'] = 'aml-formalization-proposal/v1'
        wrong_path = os.path.join(root, 'proposals', 'wrong-deliverable.json')
        _write_json(wrong_path, wrong)
        j, c = evaluate(root, wrong_path)
        assert c == 2 and j['failed_check'] == 'S0' and 'EXPECTED_DELIVERABLE' in j['detail'], j
        checks += 1

        # Pin-side negatives: mutate pins in a copied fixture root.
        root2, rel2, _ = _fixture()
        try:
            pins_path = os.path.join(root2, 'data', 'formalization-pins.json')
            pins = _read_json(pins_path, code='S0')
            pins['pins'][0]['state'] = 'SUSPENDED'
            _write_json(pins_path, pins)
            j, c = evaluate(root2, os.path.join(root2, rel2))
            assert c == 1 and j['failed_check'] == 'S2', j
            checks += 1
            pins['pins'][0]['state'] = 'PINNED'
            pins['pins'][0]['proposal_sha256'] = 'f' * 64
            _write_json(pins_path, pins)
            j, c = evaluate(root2, os.path.join(root2, rel2))
            assert c == 1 and j['failed_check'] == 'S2', j
            checks += 1
        finally:
            shutil.rmtree(root2, ignore_errors=True)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print('TASK-SPLIT-SELFTEST OK (%d checks)' % checks)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='structural gate for task-split proposals (draft-only)')
    ap.add_argument('--root', default='.')
    ap.add_argument('--proposal')
    ap.add_argument('--out')
    ap.add_argument('--json', action='store_true', dest='as_json')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.proposal:
        ap.error('--proposal is required unless --selftest is used')
    proposal_path = args.proposal if os.path.isabs(args.proposal) else os.path.join(args.root, args.proposal)
    judge, code = evaluate(args.root, proposal_path)
    if args.out:
        out_path = args.out if os.path.isabs(args.out) else os.path.join(args.root, args.out)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        _write_text(out_path, json.dumps(judge, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    if args.as_json:
        print(json.dumps(judge, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_human(judge)
    return code


if __name__ == '__main__':
    sys.exit(main())