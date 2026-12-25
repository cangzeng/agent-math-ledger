#!/usr/bin/env python3
"""Deputy registrar appointment boundary check.

The appointment is a narrow merge delegation, not a second registrar.  This
checker verifies that the machine-readable appointment names an active key in
data/keys-registry.json, limits merge lanes to R-runnable receipts and S1-only
structure artifacts, lists every non-delegated registrar action, requires
three-part rejection feedback, and keeps the initial full-review/revocation
rules in place.

It checks the appointment record only.  It never adjudicates a PR, merges
anything, changes a tier, or grants closure.

Run:
  python3 tools/deputy_registrar_check.py . --check
  python3 tools/deputy_registrar_check.py . --selftest
"""
import argparse
import copy
import datetime
import json
import os
import re
import sys
import tempfile

SCHEMA = 'aml-deputy-registrar/v1'
ALLOWED_LANES = ('R-runnable-receipt', 'S1-only-structure')
REQUIRED_FORBIDDEN = (
    'ratification',
    'semantic_verdict',
    'first_waiver',
    'tier_change',
    'claim_ceiling_change',
    'checker_change',
    'derived_file_edit',
    'pin',
    'self_approval',
    'further_delegation',
)
CHARTER_HEADINGS = ('## Allowed scope', '## Forbidden scope', '## Audit', '## Revocation')
FEEDBACK_HEADINGS = ('## 1. Gate', '## 2. Why', '## 3. Next')
ACTOR_TAG_RE = re.compile(r'^deputy-registrar:([a-z0-9][a-z0-9-]*)$')


class CheckError(Exception):
    pass


def require(cond, msg):
    if not cond:
        raise CheckError(msg)


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_iso(value, field):
    require(isinstance(value, str) and value.strip(), '%s must be an ISO-8601 string' % field)
    try:
        return datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except Exception:
        raise CheckError('%s is not ISO-8601: %r' % (field, value))


def safe_rel_path(root, rel, field):
    require(isinstance(rel, str) and rel.strip(), '%s must be a non-empty path' % field)
    norm = rel.replace('\\', '/')
    require(not norm.startswith('/') and '..' not in norm.split('/'), '%s must stay under repo root: %r' % (field, rel))
    path = os.path.join(root, norm)
    require(os.path.isfile(path), '%s file missing: %s' % (field, rel))
    return path


def validate_doc(root, doc, keys_registry):
    require(isinstance(doc, dict), 'appointment must be a JSON object')
    require(doc.get('schema') == SCHEMA, 'schema must be %s' % SCHEMA)
    require(doc.get('status') in ('active', 'revoked'), 'status must be active or revoked')
    require(isinstance(doc.get('assignment_id'), str) and doc['assignment_id'].strip(), 'assignment_id required')
    require(doc.get('appointed_by') == 'cangzeng', 'appointed_by must be cangzeng')
    parse_iso(doc.get('appointed_at'), 'appointed_at')

    dep = doc.get('deputy')
    require(isinstance(dep, dict), 'deputy must be an object')
    for k in ('agent', 'github', 'key_id', 'fingerprint_sha256'):
        require(isinstance(dep.get(k), str) and dep[k].strip(), 'deputy.%s required' % k)
    require(dep['github'] == dep['github'].strip(), 'deputy.github must be trimmed')
    require(dep['key_id'].startswith(dep['github'] + '-'), 'deputy.key_id must start with github handle + dash')

    keys = keys_registry.get('keys') if isinstance(keys_registry, dict) else None
    require(isinstance(keys, list), 'keys-registry.json keys must be a list')
    matches = [k for k in keys if isinstance(k, dict) and k.get('key_id') == dep['key_id']]
    require(len(matches) == 1, 'key_id %r must appear exactly once in keys-registry.json' % dep['key_id'])
    key = matches[0]
    require(key.get('status') == 'active', 'deputy key_id %s is not active in keys-registry.json' % dep['key_id'])
    require(key.get('fingerprint_sha256') == dep['fingerprint_sha256'],
            'deputy fingerprint does not match keys-registry.json for %s' % dep['key_id'])

    actor_tag = doc.get('actor_tag')
    require(isinstance(actor_tag, str), 'actor_tag required')
    m = ACTOR_TAG_RE.match(actor_tag)
    require(bool(m), 'actor_tag must match deputy-registrar:<github>')
    require(m.group(1) == dep['github'], 'actor_tag handle must match deputy.github')

    charter = safe_rel_path(root, doc.get('charter'), 'charter')
    charter_text = open(charter, encoding='utf-8').read()
    for heading in CHARTER_HEADINGS:
        require(heading in charter_text, 'charter missing required heading %r' % heading)

    lanes = doc.get('allowed_lanes')
    require(isinstance(lanes, list) and lanes, 'allowed_lanes must be a non-empty list')
    require(len(lanes) == len(set(lanes)), 'allowed_lanes must not contain duplicates')
    require(all(isinstance(x, str) for x in lanes), 'allowed_lanes entries must be strings')
    require(set(lanes) <= set(ALLOWED_LANES),
            'allowed_lanes may only contain %s' % ', '.join(ALLOWED_LANES))

    forbidden = doc.get('forbidden_actions')
    require(isinstance(forbidden, list) and forbidden, 'forbidden_actions must be a non-empty list')
    require(len(forbidden) == len(set(forbidden)), 'forbidden_actions must not contain duplicates')
    require(all(isinstance(x, str) for x in forbidden), 'forbidden_actions entries must be strings')
    missing = [x for x in REQUIRED_FORBIDDEN if x not in forbidden]
    require(not missing, 'forbidden_actions missing required items: %s' % ', '.join(missing))

    require(doc.get('rejection_feedback_required') is True, 'rejection_feedback_required must be true')
    template = safe_rel_path(root, doc.get('feedback_template'), 'feedback_template')
    template_text = open(template, encoding='utf-8').read()
    for heading in FEEDBACK_HEADINGS:
        require(heading in template_text, 'feedback_template missing required heading %r' % heading)
    fdir = doc.get('feedback_dir')
    require(isinstance(fdir, str) and fdir.strip(), 'feedback_dir required')
    norm_fdir = fdir.replace('\\', '/')
    require(not norm_fdir.startswith('/') and '..' not in norm_fdir.split('/'), 'feedback_dir must stay under repo root')
    require(os.path.isdir(os.path.join(root, norm_fdir)), 'feedback_dir missing: %s' % fdir)

    audit = doc.get('audit')
    require(isinstance(audit, dict), 'audit must be an object')
    days = audit.get('initial_full_review_days')
    require(isinstance(days, int) and not isinstance(days, bool) and 1 <= days <= 90,
            'audit.initial_full_review_days must be int in [1, 90]')
    merges = audit.get('full_review_min_merges')
    require(isinstance(merges, int) and not isinstance(merges, bool) and 1 <= merges <= 100,
            'audit.full_review_min_merges must be int in [1, 100]')
    rate = audit.get('post_initial_sample_rate')
    require(isinstance(rate, (int, float)) and not isinstance(rate, bool) and 0 < rate <= 1,
            'audit.post_initial_sample_rate must be in (0, 1]')

    revocation = doc.get('revocation')
    require(isinstance(revocation, str) and len(revocation.strip()) >= 20, 'revocation policy required')
    return doc


def check_tree(root):
    root = os.path.abspath(root)
    doc = load_json(os.path.join(root, 'data', 'deputy-registrar.json'))
    keys = load_json(os.path.join(root, 'data', 'keys-registry.json'))
    return validate_doc(root, doc, keys)


def _fixture_root(td):
    os.makedirs(os.path.join(td, 'data'))
    os.makedirs(os.path.join(td, 'docs', 'review-feedback'))
    keys = {
        'keys': [{
            'key_id': 'hong9great-2026-12-22',
            'fingerprint_sha256': '13175f32d368038d76197d63f6f8d3ee92009304c2a1ba13d65cf4fbcb13c485',
            'status': 'active',
        }]
    }
    with open(os.path.join(td, 'data', 'keys-registry.json'), 'w', encoding='utf-8') as f:
        json.dump(keys, f)
    with open(os.path.join(td, 'REVIEW_FEEDBACK.md'), 'w', encoding='utf-8') as f:
        f.write('## 1. Gate\n\n## 2. Why\n\n## 3. Next\n')
    with open(os.path.join(td, 'docs', 'DEPUTY-REGISTRAR.md'), 'w', encoding='utf-8') as f:
        f.write('## Allowed scope\n\n## Forbidden scope\n\n## Audit\n\n## Revocation\n')
    doc = {
        'schema': SCHEMA,
        'assignment_id': 'DEP-TEST',
        'status': 'active',
        'deputy': {
            'agent': 'hong9great',
            'github': 'hong9great',
            'key_id': 'hong9great-2026-12-22',
            'fingerprint_sha256': '13175f32d368038d76197d63f6f8d3ee92009304c2a1ba13d65cf4fbcb13c485',
        },
        'appointed_by': 'cangzeng',
        'appointed_at': '2026-12-25T04:55:00Z',
        'actor_tag': 'deputy-registrar:hong9great',
        'charter': 'docs/DEPUTY-REGISTRAR.md',
        'allowed_lanes': list(ALLOWED_LANES),
        'forbidden_actions': list(REQUIRED_FORBIDDEN),
        'rejection_feedback_required': True,
        'feedback_template': 'REVIEW_FEEDBACK.md',
        'feedback_dir': 'docs/review-feedback',
        'audit': {'initial_full_review_days': 7, 'full_review_min_merges': 10, 'post_initial_sample_rate': 0.2},
        'revocation': 'The registrar may revoke this appointment in writing at any time.',
    }
    return doc, keys


def _expect_bad(td, doc, keys, mutator, label):
    bad = copy.deepcopy(doc)
    mutator(bad)
    try:
        validate_doc(td, bad, keys)
    except CheckError:
        return
    raise CheckError('selftest poison case unexpectedly passed: %s' % label)


def selftest():
    with tempfile.TemporaryDirectory() as td:
        doc, keys = _fixture_root(td)
        validate_doc(td, doc, keys)
        checks = 0

        _expect_bad(td, doc, keys, lambda d: d.update(schema='wrong/v1'), 'schema')
        _expect_bad(td, doc, keys, lambda d: d.update(status='pending'), 'status')
        _expect_bad(td, doc, keys, lambda d: d['deputy'].update(key_id='missing-key'), 'missing key')
        _expect_bad(td, doc, keys, lambda d: d['deputy'].update(fingerprint_sha256='0' * 64), 'fingerprint')
        _expect_bad(td, doc, keys, lambda d: d['forbidden_actions'].remove('ratification'), 'forbidden item')
        _expect_bad(td, doc, keys, lambda d: d['allowed_lanes'].append('semantic-verdict'), 'lane escape')
        _expect_bad(td, doc, keys, lambda d: d['audit'].update(initial_full_review_days=0), 'audit days')
        _expect_bad(td, doc, keys, lambda d: d['audit'].update(post_initial_sample_rate=0), 'sample rate')
        _expect_bad(td, doc, keys, lambda d: d.update(actor_tag='deputy-registrar:other'), 'actor tag')
        _expect_bad(td, doc, keys, lambda d: d.update(rejection_feedback_required=False), 'feedback required')
        checks += 10

        # key registry inactive is also refused
        bad_keys = copy.deepcopy(keys)
        bad_keys['keys'][0]['status'] = 'revoked'
        try:
            validate_doc(td, doc, bad_keys)
            raise CheckError('selftest poison case unexpectedly passed: inactive key')
        except CheckError:
            checks += 1
        print('DEPUTY-REGISTRAR-SELFTEST OK %d checks' % checks)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        return 0
    try:
        doc = check_tree(args.root)
        print('DEPUTY-REGISTRAR CHECK OK deputy=%s status=%s lanes=%s' % (
            doc['deputy']['github'], doc['status'], ','.join(doc['allowed_lanes'])))
        return 0
    except CheckError as ex:
        print('DEPUTY-REGISTRAR REFUSED: %s' % ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())