#!/usr/bin/env python3
"""decomposition_check.py -- machine gate for decomposition proposals.

Schema: aml-decomposition-proposal/v1
Judge : aml-decomposition-judge/v1

A decomposition proposal is a machine-checkable partition proposal for a row's
search space. VALIDATED means the machine checks passed; it does NOT make the
shards official, reservable or eligible for checkpoint receipts. Only a
registrar merge into docs/COMPUTE-<row>.md can do that (OFFICIAL).

Checks (first failure is reported):
  C1  identity: author fingerprint is an active ed25519 key in keys-registry;
      author.github_account matches the account bound to that key.
  C2  row state: rows/<row_id>.json exists and certificate_status.state is not
      a terminal state (VERIFIED / FALSIFIED / CLOSED).
  C3  constructor whitelist + params; explicit_enum must carry a repo-contained
      elements file whose sha256 matches; count is a redundant check, not proof.
  C4  partition: sum of shard sizes == target size (C4a), and pairwise disjoint
      (C4b) using exact arithmetic.
  C5  mode: partition_of is whole_space or refine:<official_shard_id>; shard ids
      are unique and do not collide with official ids; every shard is contained
      in its target. NOTE: a whole_space alternative partition necessarily
      overlaps the official whole-space partition, so C5 does not demand
      disjointness from official shards; it checks containment and id hygiene.
  C6  bounded: every shard has an exact, finite computed size.
  C7  balance: at least two shards; min size > 0; max/min <= RATIO_BOUND (8).
      Proposal-authored advisory.max_min_ratio is displayed but never gates.

Constructor semantics:
  residue_first_value: shards by first value f(0) mod modulus == residue.
  prefix_interval:     shards are rank intervals [lo, hi) in the lexicographic
                       ordering of the parent permutation space.
  explicit_enum:       shards are explicit element sets from repo files.

The checker never executes arbitrary predicates. It is deterministic: the same
proposal bytes and same tree produce the same judge bytes (no wall-clock field).

Exit codes: 0 VALIDATED, 1 REFUSED, 2 schema/IO error (C0).
"""
import argparse
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import sys
import tempfile

SCHEMA = 'aml-decomposition-proposal/v1'
JUDGE_SCHEMA = 'aml-decomposition-judge/v1'
DECISION_SCHEMA = 'aml-decomposition-decision/v1'
RATIO_BOUND = 8
ROW_RE = re.compile(r'^ROW-\d{4}-\d{4}$')
PROPOSAL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
SHARD_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,40}$')
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
DATE_SUFFIX_RE = re.compile(r'^(.*?)(?:-github-account)?-\d{4}-\d{2}-\d{2}$')
GH_ACCOUNT_RE = re.compile(r'GitHub account ([A-Za-z0-9_.-]+)', re.I)
TERMINAL_ROW_STATES = ('VERIFIED', 'FALSIFIED', 'CLOSED')
CHECK_IDS = ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7')
CONSTRUCTOR_REGISTRY = {
    'residue_first_value': {'ratio_bound': RATIO_BOUND},
    'prefix_interval': {'ratio_bound': RATIO_BOUND},
    'explicit_enum': {'ratio_bound': RATIO_BOUND},
}
REGISTERED_CONSTRUCTORS = tuple(CONSTRUCTOR_REGISTRY)


class CheckError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _hex64(x):
    return isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x.lower())


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _read_json(path, code='C0'):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception as ex:
        raise CheckError(code, 'cannot read JSON %s: %s' % (path, ex))


def _canonical_key(elem):
    return json.dumps(elem, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


# ---------------------------------------------------------------------------
# Space primitives

def _perm_space(n, mod=None, r=None):
    return {
        'type': 'permutations',
        'n': n,
        'first_residue': None if mod is None else {'mod': mod, 'r': r},
    }


def _perm_size(n, mod=None, r=None):
    if not _is_int(n) or n < 1:
        raise CheckError('C6', 'n must be a positive integer')
    if mod is None:
        return math.factorial(n)
    if not _is_int(mod) or mod < 1 or not _is_int(r):
        raise CheckError('C3', 'invalid first_residue parameters')
    count = sum(1 for v in range(n) if v % mod == r)
    return count * math.factorial(n - 1)


def _space_size(space):
    t = space.get('type')
    if t == 'permutations':
        fr = space.get('first_residue')
        if fr is None:
            return _perm_size(space['n'])
        return _perm_size(space['n'], fr['mod'], fr['r'])
    if t == 'interval':
        return space['hi'] - space['lo']
    if t == 'explicit':
        return len(space['keys'])
    raise CheckError('C6', 'unknown space type %r' % (t,))


def _element_in_space(elem, space):
    t = space.get('type')
    if t == 'permutations':
        n = space['n']
        if not isinstance(elem, list) or len(elem) != n:
            return False
        if not all(_is_int(x) for x in elem):
            return False
        if sorted(elem) != list(range(n)):
            return False
        fr = space.get('first_residue')
        if fr is not None and elem[0] % fr['mod'] != fr['r']:
            return False
        return True
    if t == 'explicit':
        return _canonical_key(elem) in space['keys']
    return False


def _space_subset(child, parent):
    """Exact subset test for permutation or explicit spaces."""
    ct, pt = child.get('type'), parent.get('type')
    if ct == 'permutations' and pt == 'permutations':
        if child.get('n') != parent.get('n'):
            return False
        pf = parent.get('first_residue')
        cf = child.get('first_residue')
        if pf is None:
            return True
        if cf is None:
            return False
        # Finite-domain inclusion over first values.  Divisibility of moduli is
        # sufficient only when the child class is non-empty and aligned; over
        # S_n an empty or coincident finite residue class can still be a subset.
        return all(v % cf['mod'] != cf['r'] or v % pf['mod'] == pf['r']
                   for v in range(child['n']))
    if ct == 'explicit' and pt in ('permutations', 'explicit'):
        return all(_element_in_space(obj, parent)
                   for obj in child['elements'].values())
    return False


def _crt_least_nonnegative(r_a, m_a, r_b, m_b):
    """Least nonnegative solution of x = r_a (mod m_a), x = r_b (mod m_b).

    Returns None when the two congruences are incompatible.  The solution is
    exact; restricting it to [0, n) later is what makes the finite-n disjointness
    predicate stronger than a bare gcd test when lcm(m_a, m_b) >= n.
    """
    g = math.gcd(m_a, m_b)
    if (r_a - r_b) % g != 0:
        return None
    lcm = (m_a // g) * m_b
    m_b_reduced = m_b // g
    if m_b_reduced == 1:
        return r_a % lcm
    inv = pow(m_a // g, -1, m_b_reduced)
    k = (((r_b - r_a) // g) * inv) % m_b_reduced
    return (r_a + m_a * k) % lcm


def _spaces_disjoint(a, b):
    at, bt = a.get('type'), b.get('type')
    if at == 'permutations' and bt == 'permutations':
        if a.get('n') != b.get('n'):
            return True
        fa, fb = a.get('first_residue'), b.get('first_residue')
        if fa is None or fb is None:
            return False
        first = _crt_least_nonnegative(fa['r'], fa['mod'], fb['r'], fb['mod'])
        return first is None or first >= a['n']
    if at == 'interval' and bt == 'interval':
        return a['hi'] <= b['lo'] or b['hi'] <= a['lo']
    if at == 'explicit' and bt == 'explicit':
        return a['keys'].isdisjoint(b['keys'])
    return False


# ---------------------------------------------------------------------------
# Repo loaders

def _load_row_state(root, row_id):
    if not isinstance(row_id, str) or not ROW_RE.match(row_id):
        raise CheckError('C0', 'row_id must match ROW-YYYY-NNNN')
    path = os.path.join(root, 'rows', row_id + '.json')
    if not os.path.isfile(path):
        raise CheckError('C2', 'row file not found: rows/%s.json' % row_id)
    doc = _read_json(path, code='C2')
    if not isinstance(doc, dict):
        raise CheckError('C2', 'row file is not a JSON object')
    cs = doc.get('certificate_status')
    state = cs.get('state') if isinstance(cs, dict) else doc.get('state')
    if not isinstance(state, str) or not state.strip():
        raise CheckError('C2', 'row certificate_status.state missing')
    if state.strip().upper() in TERMINAL_ROW_STATES:
        raise CheckError('C2', 'target row is in terminal state %s' % state)
    return state


def _parse_official_doc(root, row_id):
    path = os.path.join(root, 'docs', 'COMPUTE-%s.md' % row_id)
    if not os.path.isfile(path):
        raise CheckError('C5', 'official compute doc not found: docs/COMPUTE-%s.md' % row_id)
    try:
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
    except OSError as ex:
        raise CheckError('C5', 'cannot read official compute doc: %s' % ex)

    nm = re.search(r'--n\s+(\d+)', text)
    sm = re.search(r'--shards\s+(\d+)', text)
    if not nm or not sm:
        raise CheckError('C5', 'compute doc missing --n / --shards template')
    n = int(nm.group(1))
    shards_count = int(sm.group(1))
    if n < 2 or shards_count < 2:
        raise CheckError('C5', 'compute doc has invalid n/shards (%r/%r)' % (n, shards_count))

    shards = {}
    for line in text.splitlines():
        if '|' not in line:
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3:
            continue
        sid = cells[0].strip().strip('`')
        if not re.match(r'^S\d+$', sid):
            continue
        try:
            idx = int(cells[1].strip().strip('`'))
        except ValueError:
            continue
        m = re.search(r'\{([^}]*)\}', cells[2])
        if not m:
            continue
        parts = [p.strip() for p in m.group(1).split(',') if p.strip()]
        try:
            first_values = sorted(int(p) for p in parts)
        except ValueError:
            raise CheckError('C5', 'unparseable first-value set for %s' % sid)
        if not (0 <= idx < shards_count):
            raise CheckError('C5', 'shard %s index %d outside 0..%d' % (sid, idx, shards_count - 1))
        expected = sorted(v for v in range(n) if v % shards_count == idx)
        if first_values != expected:
            raise CheckError(
                'C5', 'shard %s first-value set %r != expected %r' % (sid, first_values, expected))
        if sid in shards:
            raise CheckError('C5', 'duplicate official shard id %s' % sid)
        shards[sid] = {
            'id': sid,
            'index': idx,
            'first_values': first_values,
            'space': _perm_space(n, shards_count, idx),
        }
    if len(shards) != shards_count:
        raise CheckError('C5', 'expected %d official shards, parsed %d' % (shards_count, len(shards)))
    return {
        'row_id': row_id,
        'n': n,
        'shards_count': shards_count,
        'shards': shards,
        'official_ids': set(shards),
    }


def official_shard_ids(root, row_id):
    cfg = _parse_official_doc(os.path.abspath(root), row_id)
    return sorted(cfg['shards'])


def official_parent_map(root, row_id):
    cfg = _parse_official_doc(os.path.abspath(root), row_id)
    return {sid: dict(cfg['shards'][sid]['space']) for sid in sorted(cfg['shards'])}


def _resolve_target(root, row_id, partition_of):
    cfg = _parse_official_doc(os.path.abspath(root), row_id)
    if not isinstance(partition_of, str) or not partition_of:
        raise CheckError('C5', 'partition_of must be whole_space or refine:<official_shard_id>')
    if partition_of == 'whole_space':
        space = _perm_space(cfg['n'])
        return space, cfg, {'mode': 'whole_space', 'target_id': 'whole_space', 'parent': None}
    if partition_of.startswith('refine:'):
        parent_id = partition_of.split(':', 1)[1]
        if parent_id not in cfg['shards']:
            raise CheckError('C5', 'refine parent %r is not an official shard' % parent_id)
        space = dict(cfg['shards'][parent_id]['space'])
        return space, cfg, {'mode': 'refine', 'target_id': parent_id, 'parent': parent_id}
    raise CheckError('C5', 'partition_of must be whole_space or refine:<official_shard_id>')


def load_official_space(root, row_id, partition_of):
    """Return the target permutation space for partition_of."""
    space, _cfg, _meta = _resolve_target(root, row_id, partition_of)
    return space


def _identity_check(root, author):
    fp = str(author.get('ed25519_fingerprint') or '').strip().lower()
    account = str(author.get('github_account') or '').strip().lower()
    if not _hex64(fp):
        raise CheckError('C1', 'author.ed25519_fingerprint must be 64-hex lowercase')
    if not account:
        raise CheckError('C1', 'author.github_account must be non-empty')
    path = os.path.join(root, 'data', 'keys-registry.json')
    if not os.path.isfile(path):
        raise CheckError('C1', 'keys-registry missing')
    doc = _read_json(path, code='C1')
    for k in doc.get('keys', []) if isinstance(doc, dict) else []:
        if str(k.get('fingerprint_sha256') or '').strip().lower() != fp:
            continue
        if k.get('status') != 'active':
            raise CheckError('C1', 'key %s is not active' % k.get('key_id'))
        if k.get('sig_alg') != 'ed25519':
            raise CheckError('C1', 'key %s is not an ed25519 key' % k.get('key_id'))
        purpose = str(k.get('purpose') or '')
        m = GH_ACCOUNT_RE.search(purpose)
        if m:
            ident = m.group(1).lower()
        else:
            m2 = DATE_SUFFIX_RE.match(str(k.get('key_id') or ''))
            ident = (m2.group(1) if m2 else str(k.get('key_id') or '')).lower()
        if ident != account:
            raise CheckError(
                'C1', 'author.github_account %r does not match keys-registry account %r for key %s'
                % (account, ident, k.get('key_id')))
        return ident, k.get('key_id')
    raise CheckError('C1', 'author.ed25519_fingerprint %s is not in active keys-registry' % fp)


def _safe_rel_path(root, rel, code='C3'):
    if not isinstance(rel, str) or not rel.strip():
        raise CheckError(code, 'elements_path must be a non-empty string')
    norm = rel.replace('\\', '/')
    if norm.startswith('/') or os.path.isabs(rel) or any(p == '..' for p in norm.split('/')):
        raise CheckError(code, 'elements_path must be a repo-relative path without ..')
    root_real = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root_real, norm))
    try:
        common = os.path.commonpath([root_real, full])
    except ValueError:
        common = ''
    if common != root_real:
        raise CheckError(code, 'elements_path escapes repository root')
    if not os.path.isfile(full):
        raise CheckError(code, 'elements file not found: %s' % rel)
    return full


def _load_explicit_space(root, params):
    if not isinstance(params, dict):
        raise CheckError('C3', 'constructor_params must be an object')
    rel = params.get('elements_path')
    want_sha = str(params.get('elements_sha256') or '').strip().lower()
    if not _hex64(want_sha):
        raise CheckError('C3', 'explicit_enum requires 64-hex elements_sha256')
    path = _safe_rel_path(root, rel, code='C3')
    got_sha = _sha256_file(path)
    if got_sha != want_sha:
        raise CheckError('C3', 'elements_sha256 mismatch: file=%s declared=%s' % (got_sha, want_sha))
    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except Exception as ex:
        raise CheckError('C3', 'elements file is not valid JSON: %s' % ex)
    elements = doc.get('elements') if isinstance(doc, dict) else doc
    if not isinstance(elements, list):
        raise CheckError('C3', 'elements file must be a JSON array or {"elements": [...]}')
    if 'count' in params:
        if not _is_int(params['count']) or params['count'] != len(elements):
            raise CheckError('C3', 'explicit_enum count=%r != actual len(elements)=%d'
                             % (params.get('count'), len(elements)))
    keys = {}
    values = {}
    for idx, elem in enumerate(elements):
        k = _canonical_key(elem)
        if k in keys:
            raise CheckError('C3', 'explicit elements file has duplicate element at index %d' % idx)
        keys[k] = True
        values[k] = elem
    return {
        'type': 'explicit',
        'keys': frozenset(keys),
        'elements': values,
    }


def _validate_constructor_params(root, constructor, params):
    if not isinstance(params, dict):
        raise CheckError('C3', 'constructor_params must be an object')
    if constructor == 'residue_first_value':
        m = params.get('modulus')
        r = params.get('residue')
        if not _is_int(m) or m < 1:
            raise CheckError('C3', 'residue_first_value requires integer modulus >= 1')
        if not _is_int(r) or not (0 <= r < m):
            raise CheckError('C3', 'residue_first_value requires integer residue in [0, modulus)')
        return {'kind': 'residue', 'modulus': m, 'residue': r}
    if constructor == 'prefix_interval':
        lo, hi = params.get('lo'), params.get('hi')
        if not _is_int(lo) or not _is_int(hi) or lo < 0 or hi <= lo:
            raise CheckError('C3', 'prefix_interval requires integers 0 <= lo < hi')
        return {'kind': 'interval', 'lo': lo, 'hi': hi}
    if constructor == 'explicit_enum':
        return {'kind': 'explicit', 'space': _load_explicit_space(root, params)}
    raise CheckError('C3', 'constructor %r not in whitelist %s'
                     % (constructor, ', '.join(REGISTERED_CONSTRUCTORS)))


def _validate_shape(doc):
    if not isinstance(doc, dict):
        raise CheckError('C0', 'proposal must be a JSON object')
    if doc.get('schema') != SCHEMA:
        raise CheckError('C0', 'schema must be %s' % SCHEMA)
    pid = doc.get('proposal_id')
    if not isinstance(pid, str) or not PROPOSAL_ID_RE.match(pid):
        raise CheckError('C0', 'proposal_id must match %s' % PROPOSAL_ID_RE.pattern)
    rid = doc.get('row_id')
    if not isinstance(rid, str) or not ROW_RE.match(rid):
        raise CheckError('C0', 'row_id must match ROW-YYYY-NNNN')
    author = doc.get('author')
    if not isinstance(author, dict):
        raise CheckError('C0', 'author must be an object')
    if not isinstance(author.get('github_account'), str) or not author['github_account'].strip():
        raise CheckError('C0', 'author.github_account must be a non-empty string')
    if not _hex64(author.get('ed25519_fingerprint')):
        raise CheckError('C0', 'author.ed25519_fingerprint must be 64-hex lowercase')
    if not isinstance(doc.get('constructor'), str) or not doc['constructor'].strip():
        raise CheckError('C0', 'constructor must be a non-empty string')
    if not isinstance(doc.get('partition_of'), str) or not doc['partition_of'].strip():
        raise CheckError('C0', 'partition_of must be a non-empty string')
    shards = doc.get('shards')
    if not isinstance(shards, list):
        raise CheckError('C0', 'shards must be an array')
    for i, s in enumerate(shards):
        if not isinstance(s, dict):
            raise CheckError('C0', 'shards[%d] must be an object' % i)
        sid = s.get('shard_id')
        if not isinstance(sid, str) or not SHARD_ID_RE.match(sid):
            raise CheckError('C0', 'shards[%d].shard_id is invalid' % i)
        if not isinstance(s.get('constructor_params'), dict):
            raise CheckError('C0', 'shards[%d].constructor_params must be an object' % i)
    if 'timestamp' in doc and not isinstance(doc['timestamp'], str):
        raise CheckError('C0', 'timestamp must be a string when present')


def _empty_checks():
    return {k: 'NOT_RUN' for k in CHECK_IDS}


def _judge(proposal_rel, proposal_sha, doc, state, failed_check, detail, checks):
    doc = doc if isinstance(doc, dict) else {}
    author = doc.get('author') if isinstance(doc.get('author'), dict) else {}
    return {
        'schema': JUDGE_SCHEMA,
        'proposal': proposal_rel,
        'proposal_sha256': proposal_sha,
        'proposal_id': doc.get('proposal_id'),
        'row_id': doc.get('row_id'),
        'partition_of': doc.get('partition_of'),
        'constructor': doc.get('constructor'),
        'author_account': author.get('github_account'),
        'state': state,
        'failed_check': failed_check,
        'detail': detail,
        'checks': checks,
        'advisory': doc.get('advisory'),
        'reservable': False,
        'checkpoint_allowed': False,
        'official': False,
        'next_state': 'OFFICIAL requires registrar merge into docs/COMPUTE-<row_id>.md',
        'verifiable_by': 'python3 tools/decomposition_check.py --proposal <path> --root . --json',
        'judge_sha256_note': 'deterministic; same tree + same proposal bytes reproduce this file byte-identical',
    }


def decision_view(judge):
    """Canonical decision-only view for dual-path hash comparison.

    The full judge carries prose detail strings; two independent implementations
    cannot be required to phrase prose identically.  What they must agree on is
    the machine decision: state, failed check, per-check status, and the pinned
    proposal bytes.
    """
    return {
        'schema': DECISION_SCHEMA,
        'proposal_sha256': judge.get('proposal_sha256'),
        'state': judge.get('state'),
        'failed_check': judge.get('failed_check'),
        'checks': judge.get('checks'),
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
        judge = _judge(rel, None, None, 'REFUSED', 'C0', 'cannot read proposal: %s' % ex,
                       _empty_checks())
        return judge, 2
    checks = _empty_checks()
    try:
        try:
            doc = json.loads(raw.decode('utf-8'))
        except Exception as ex:
            raise CheckError('C0', 'proposal is not valid JSON: %s' % ex)
        _validate_shape(doc)
    except CheckError as ex:
        judge = _judge(rel, sha, doc if 'doc' in locals() else None, 'REFUSED', 'C0',
                       ex.message, checks)
        return judge, 2

    active = None
    try:
        active = 'C1'
        _identity_check(root, doc['author'])
        checks['C1'] = 'PASS'

        active = 'C2'
        row_state = _load_row_state(root, doc['row_id'])
        checks['C2'] = 'PASS'

        active = 'C3'
        ctor = doc['constructor']
        if ctor not in REGISTERED_CONSTRUCTORS:
            raise CheckError('C3', 'constructor %r not in whitelist %s'
                             % (ctor, ', '.join(REGISTERED_CONSTRUCTORS)))
        prepared = []
        for s in doc['shards']:
            prepared.append(_validate_constructor_params(
                root, ctor, s['constructor_params']))
        checks['C3'] = 'PASS'

        active = 'C5'
        target, cfg, meta = _resolve_target(root, doc['row_id'], doc['partition_of'])
        target_size = _space_size(target)
        ids = [s['shard_id'] for s in doc['shards']]
        if len(set(ids)) != len(ids):
            raise CheckError('C5', 'duplicate shard_id in proposal')
        collision = sorted(set(ids) & cfg['official_ids'])
        if collision:
            raise CheckError('C5', 'shard_id collides with official shard(s): %s'
                             % ', '.join(collision))
        spaces = []
        for shard, prep in zip(doc['shards'], prepared):
            sid = shard['shard_id']
            if prep['kind'] == 'residue':
                sp = _perm_space(cfg['n'], prep['modulus'], prep['residue'])
            elif prep['kind'] == 'interval':
                sp = {'type': 'interval', 'lo': prep['lo'], 'hi': prep['hi']}
                if not (0 <= sp['lo'] < sp['hi'] <= target_size):
                    raise CheckError('C5', 'interval shard %s [%d,%d) outside target size %d'
                                     % (sid, sp['lo'], sp['hi'], target_size))
            else:
                sp = prep['space']
            if sp['type'] == 'explicit':
                for obj in sp['elements'].values():
                    if not _element_in_space(obj, target):
                        raise CheckError('C5', 'shard %s contains element outside target space' % sid)
            elif sp['type'] == 'permutations':
                if not _space_subset(sp, target):
                    raise CheckError('C5', 'shard %s is not contained in target %s'
                                     % (sid, meta['target_id']))
            spaces.append(sp)
        checks['C5'] = 'PASS'

        active = 'C4'
        sizes = [_space_size(sp) for sp in spaces]
        total = sum(sizes)
        if total != target_size:
            raise CheckError('C4a', 'sum(|Si|)=%d != |target|=%d' % (total, target_size))
        for i in range(len(spaces)):
            for j in range(i + 1, len(spaces)):
                if not _spaces_disjoint(spaces[i], spaces[j]):
                    raise CheckError('C4b', '%s ∩ %s != ∅' % (ids[i], ids[j]))
        checks['C4'] = 'PASS'

        active = 'C6'
        for sid, sz in zip(ids, sizes):
            if not _is_int(sz) or sz < 0:
                raise CheckError('C6', 'shard %s has invalid size %r' % (sid, sz))
        if target_size <= 0:
            raise CheckError('C6', 'target space has non-positive size')
        checks['C6'] = 'PASS'

        active = 'C7'
        if len(spaces) < 2:
            raise CheckError('C7', 'decomposition requires at least 2 shards')
        min_sz, max_sz = min(sizes), max(sizes)
        if min_sz <= 0:
            raise CheckError('C7', 'empty shard (min size 0)')
        ratio_bound = CONSTRUCTOR_REGISTRY[ctor]['ratio_bound']
        if max_sz > ratio_bound * min_sz:
            raise CheckError('C7', 'max_min_ratio %.3f > %d (max=%d, min=%d)'
                             % (float(max_sz) / float(min_sz), ratio_bound, max_sz, min_sz))
        checks['C7'] = 'PASS'

        detail = ('valid partition of %s: %d shards, target_size=%d, max_min_ratio=%.3f; '
                  'VALIDATED only (not official, not reservable)' % (
                      meta['target_id'], len(spaces), target_size,
                      float(max_sz) / float(min_sz)))
        return _judge(rel, sha, doc, 'VALIDATED', None, detail, checks), 0
    except CheckError as ex:
        base = ex.code[:2] if ex.code.startswith('C4') else ex.code
        if base in checks:
            checks[base] = 'FAIL'
        detail = 'row state=%s; %s' % (locals().get('row_state', 'UNMEASURED'), ex.message) \
            if ex.code in ('C3', 'C4a', 'C4b', 'C5', 'C6', 'C7') and 'row_state' in locals() \
            else ex.message
        return _judge(rel, sha, doc, 'REFUSED', ex.code, detail, checks), (
            2 if ex.code == 'C0' else 1)


# ---------------------------------------------------------------------------
# Selftest

def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def _make_fixture(root, row_id='ROW-2026-9001', state='SUSPENDED'):
    os.makedirs(os.path.join(root, 'rows'), exist_ok=True)
    os.makedirs(os.path.join(root, 'docs'), exist_ok=True)
    os.makedirs(os.path.join(root, 'data'), exist_ok=True)
    os.makedirs(os.path.join(root, 'proposals', 'elements'), exist_ok=True)
    _write_json(os.path.join(root, 'data', 'keys-registry.json'), {
        'registry': 'keys-registry/v1',
        'keys': [{
            'key_id': 'tester-2026-12-24',
            'sig_alg': 'ed25519',
            'fingerprint_sha256': 'a' * 64,
            'purpose': 'fixture key (GitHub account tester)',
            'status': 'active',
        }],
    })
    _write_json(os.path.join(root, 'rows', row_id + '.json'), {
        'row_id': row_id,
        'certificate_status': {'state': state, 'certificates': []},
    })
    doc = (
        '# 算力分片工单：%s\n\n'
        '```text\n'
        'python tools/costas_search.py --n 4 --shard <s> --shards 2 --max-steps <B>\n'
        '```\n\n'
        '## 2. 分片表\n\n'
        '| shard | `--shard` | 首值 f(0) 集合 | 状态 | 预约者 |\n'
        '|---|---:|---|---|---|\n'
        '| `S00` | 0 | {0,2} | open | — |\n'
        '| `S01` | 1 | {1,3} | open | — |\n'
    )
    with open(os.path.join(root, 'docs', 'COMPUTE-%s.md' % row_id), 'w',
              encoding='utf-8', newline='\n') as fh:
        fh.write(doc)


def _base_proposal(proposal_id, constructor, partition_of, shards, **extra):
    doc = {
        'schema': SCHEMA,
        'proposal_id': proposal_id,
        'row_id': 'ROW-2026-9001',
        'author': {
            'github_account': 'tester',
            'ed25519_fingerprint': 'a' * 64,
        },
        'constructor': constructor,
        'partition_of': partition_of,
        'shards': shards,
        'timestamp': '2026-12-24T05:00:00Z',
    }
    doc.update(extra)
    return doc


def selftest():
    ok = True
    count = 0

    def check(label, cond, extra=''):
        nonlocal ok, count
        count += 1
        passed = bool(cond)
        ok = ok and passed
        print('%s  %-58s%s' % ('PASS' if passed else 'FAIL', label,
                               ('' if passed or not extra else ' :: ' + extra)))

    td = tempfile.mkdtemp(prefix='decomp-selftest-')
    try:
        root = os.path.join(td, 'repo')
        _make_fixture(root)
        rid = 'ROW-2026-9001'

        # loader tests
        check('official_shard_ids parses fixture', official_shard_ids(root, rid) == ['S00', 'S01'])
        pm = official_parent_map(root, rid)
        check('official_parent_map has both shards', sorted(pm) == ['S00', 'S01'])
        check('whole_space size = 4! = 24', _space_size(load_official_space(root, rid, 'whole_space')) == 24)
        check('refine:S00 size = 2*3! = 12', _space_size(load_official_space(root, rid, 'refine:S00')) == 12)

        pdir = os.path.join(root, 'proposals')
        seq = [0]

        def write_prop(doc):
            seq[0] += 1
            name = '%s.json' % doc.get('proposal_id', 'p%d' % seq[0])
            path = os.path.join(pdir, name)
            _write_json(path, doc)
            return path

        def expect(label, doc, want_state, want_failed=None, want_rc=None):
            path = write_prop(doc)
            judge, rc = check_proposal(root, path)
            cond = judge['state'] == want_state
            if want_failed is not None:
                cond = cond and judge.get('failed_check') == want_failed
            if want_rc is not None:
                cond = cond and rc == want_rc
            check(label, cond, 'state=%s failed=%s rc=%s detail=%s' % (
                judge['state'], judge.get('failed_check'), rc, judge.get('detail')))
            return path, judge, rc

        # positive: refine S00 with mod 32-like 4-way? fixture uses n=4, mod 4
        expect('positive: refine S00 by residue mod 4 (2 shards)', _base_proposal(
            'p-refine-ok', 'residue_first_value', 'refine:S00', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M02', 'constructor_params': {'modulus': 4, 'residue': 2}},
            ]), 'VALIDATED', None, 0)

        # positive: whole-space alternative partition (does not check disjoint from official)
        expect('positive: whole_space residue mod 4 (4 shards)', _base_proposal(
            'p-whole-ok', 'residue_first_value', 'whole_space', [
                {'shard_id': 'M%02d' % r, 'constructor_params': {'modulus': 4, 'residue': r}}
                for r in range(4)
            ]), 'VALIDATED', None, 0)

        # Finite-n exactness: moduli 3 and 5 are compatible mod gcd=1, but their
        # least CRT solution is 8 >= n=4; over S_4 the residue classes {1} and
        # {3} are empty-intersection.  A bare gcd test would falsely call this
        # overlap and refuse a valid partition.  The partition below is exact
        # on first values {0,1,2,3}.
        expect('positive: finite-n residue disjointness (mod 3 vs 5)', _base_proposal(
            'p-finite-n-disjoint', 'residue_first_value', 'whole_space', [
                {'shard_id': 'M31', 'constructor_params': {'modulus': 3, 'residue': 1}},
                {'shard_id': 'M53', 'constructor_params': {'modulus': 5, 'residue': 3}},
                {'shard_id': 'M40', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M42', 'constructor_params': {'modulus': 4, 'residue': 2}},
            ]), 'VALIDATED', None, 0)

        # C5: wrong refinement parent
        expect('C5: refine S00 with residues outside parent', _base_proposal(
            'p-c5-wrong', 'residue_first_value', 'refine:S00', [
                {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
                {'shard_id': 'M03', 'constructor_params': {'modulus': 4, 'residue': 3}},
            ]), 'REFUSED', 'C5', 1)

        # C4a: missing shard
        expect('C4a: missing shard (sum != target)', _base_proposal(
            'p-c4a-short', 'residue_first_value', 'refine:S00', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
            ]), 'REFUSED', 'C4a', 1)

        # C4b: overlapping residue shards
        expect('C4b: duplicate residue shards overlap', _base_proposal(
            'p-c4b-overlap', 'residue_first_value', 'refine:S00', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M04', 'constructor_params': {'modulus': 4, 'residue': 0}},
            ]), 'REFUSED', 'C4b', 1)

        # prefix_interval positive and C7 imbalance with advisory ignored
        expect('positive: prefix_interval whole_space halves', _base_proposal(
            'p-prefix-ok', 'prefix_interval', 'whole_space', [
                {'shard_id': 'P00', 'constructor_params': {'lo': 0, 'hi': 12}},
                {'shard_id': 'P01', 'constructor_params': {'lo': 12, 'hi': 24}},
            ]), 'VALIDATED', None, 0)

        expect('C7: fixed ratio bound beats advisory 1000', _base_proposal(
            'p-c7-ratio', 'prefix_interval', 'whole_space', [
                {'shard_id': 'P00', 'constructor_params': {'lo': 0, 'hi': 1}},
                {'shard_id': 'P01', 'constructor_params': {'lo': 1, 'hi': 24}},
            ], advisory={'max_min_ratio': 1000}), 'REFUSED', 'C7', 1)

        # explicit_enum fixtures
        perms = [list(p) for p in itertools.permutations(range(4))]
        epath_a = os.path.join(root, 'proposals', 'elements', 'a.json')
        epath_b = os.path.join(root, 'proposals', 'elements', 'b.json')
        _write_json(epath_a, {'elements': perms[:12]})
        _write_json(epath_b, {'elements': perms[12:24]})
        sha_a = _sha256_file(epath_a)
        sha_b = _sha256_file(epath_b)

        def explicit_shards(pa, sa, pb, sb, count=12):
            return [
                {'shard_id': 'E00', 'constructor_params': {
                    'elements_path': pa, 'elements_sha256': sa, 'count': count}},
                {'shard_id': 'E01', 'constructor_params': {
                    'elements_path': pb, 'elements_sha256': sb, 'count': count}},
            ]

        expect('positive: explicit_enum whole_space split 12+12', _base_proposal(
            'p-explicit-ok', 'explicit_enum', 'whole_space',
            explicit_shards('proposals/elements/a.json', sha_a,
                            'proposals/elements/b.json', sha_b)),
            'VALIDATED', None, 0)

        epath_overlap = os.path.join(root, 'proposals', 'elements', 'b_overlap.json')
        _write_json(epath_overlap, {'elements': perms[12:23] + [perms[0]]})
        sha_overlap = _sha256_file(epath_overlap)
        expect('C4b: explicit_enum overlap caught with real sets', _base_proposal(
            'p-explicit-overlap', 'explicit_enum', 'whole_space',
            [{'shard_id': 'E00', 'constructor_params': {
                'elements_path': 'proposals/elements/a.json', 'elements_sha256': sha_a, 'count': 12}},
             {'shard_id': 'E01', 'constructor_params': {
                'elements_path': 'proposals/elements/b_overlap.json',
                'elements_sha256': sha_overlap, 'count': 12}}]),
            'REFUSED', 'C4b', 1)

        expect('C3: explicit_enum missing elements file', _base_proposal(
            'p-explicit-missing', 'explicit_enum', 'whole_space',
            [{'shard_id': 'E00', 'constructor_params': {
                'elements_path': 'proposals/elements/nope.json', 'elements_sha256': 'c' * 64}},
             {'shard_id': 'E01', 'constructor_params': {
                'elements_path': 'proposals/elements/b.json', 'elements_sha256': sha_b}}]),
            'REFUSED', 'C3', 1)

        expect('C3: explicit_enum sha256 mismatch', _base_proposal(
            'p-explicit-sha', 'explicit_enum', 'whole_space',
            [{'shard_id': 'E00', 'constructor_params': {
                'elements_path': 'proposals/elements/a.json', 'elements_sha256': 'd' * 64}},
             {'shard_id': 'E01', 'constructor_params': {
                'elements_path': 'proposals/elements/b.json', 'elements_sha256': sha_b}}]),
            'REFUSED', 'C3', 1)

        expect('C3: unknown constructor refused', _base_proposal(
            'p-c3-ctor', 'magic_constructor', 'whole_space', [
                {'shard_id': 'X00', 'constructor_params': {}},
                {'shard_id': 'X01', 'constructor_params': {}},
            ]), 'REFUSED', 'C3', 1)

        # identity and row state poison
        bad_auth = _base_proposal('p-c1-bad', 'residue_first_value', 'whole_space', [
            {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
            {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
        ])
        bad_auth['author']['ed25519_fingerprint'] = 'b' * 64
        expect('C1: unregistered fingerprint refused', bad_auth, 'REFUSED', 'C1', 1)

        _write_json(os.path.join(root, 'rows', rid + '.json'), {
            'row_id': rid, 'certificate_status': {'state': 'VERIFIED'}})
        expect('C2: terminal row state refused', _base_proposal(
            'p-c2-closed', 'residue_first_value', 'whole_space', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
                {'shard_id': 'M02', 'constructor_params': {'modulus': 4, 'residue': 2}},
                {'shard_id': 'M03', 'constructor_params': {'modulus': 4, 'residue': 3}},
            ]), 'REFUSED', 'C2', 1)
        _write_json(os.path.join(root, 'rows', rid + '.json'), {
            'row_id': rid, 'certificate_status': {'state': 'SUSPENDED'}})

        expect('C5: shard_id collision with official S00', _base_proposal(
            'p-c5-collide', 'residue_first_value', 'whole_space', [
                {'shard_id': 'S00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
                {'shard_id': 'M02', 'constructor_params': {'modulus': 4, 'residue': 2}},
                {'shard_id': 'M03', 'constructor_params': {'modulus': 4, 'residue': 3}},
            ]), 'REFUSED', 'C5', 1)

        # schema error (exit 2)
        expect('C0: schema error exit 2', {'schema': 'wrong'}, 'REFUSED', 'C0', 2)

        # loader poison: tampered official shard table must be refused
        bad_root = os.path.join(td, 'bad-doc')
        _make_fixture(bad_root)
        bad_doc = os.path.join(bad_root, 'docs', 'COMPUTE-%s.md' % rid)
        with open(bad_doc, encoding='utf-8') as fh:
            txt = fh.read()
        txt = txt.replace('{0,2}', '{0,1}')
        with open(bad_doc, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)
        parser_bad = False
        try:
            official_shard_ids(bad_root, rid)
        except CheckError as ex:
            parser_bad = ex.code == 'C5'
        check('loader poison: tampered official shard set -> C5', parser_bad)

        missing_root = os.path.join(td, 'missing-doc')
        _make_fixture(missing_root)
        os.remove(os.path.join(missing_root, 'docs', 'COMPUTE-%s.md' % rid))
        parser_missing = False
        try:
            official_shard_ids(missing_root, rid)
        except CheckError as ex:
            parser_missing = ex.code == 'C5'
        check('loader poison: missing COMPUTE doc -> C5', parser_missing)

        expect('C5: unknown refine parent refused', _base_proposal(
            'p-c5-parent', 'residue_first_value', 'refine:S99', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
            ]), 'REFUSED', 'C5', 1)

        expect('C5: prefix_interval beyond target refused', _base_proposal(
            'p-c5-bounds', 'prefix_interval', 'refine:S00', [
                {'shard_id': 'P00', 'constructor_params': {'lo': 0, 'hi': 7}},
                {'shard_id': 'P01', 'constructor_params': {'lo': 7, 'hi': 13}},
            ]), 'REFUSED', 'C5', 1)

        expect('C3: explicit count mismatch refused', _base_proposal(
            'p-c3-count', 'explicit_enum', 'whole_space',
            explicit_shards('proposals/elements/a.json', sha_a,
                            'proposals/elements/b.json', sha_b, count=11)),
            'REFUSED', 'C3', 1)

        # determinism
        p_good = write_prop(_base_proposal(
            'p-determinism', 'residue_first_value', 'whole_space', [
                {'shard_id': 'M00', 'constructor_params': {'modulus': 4, 'residue': 0}},
                {'shard_id': 'M01', 'constructor_params': {'modulus': 4, 'residue': 1}},
                {'shard_id': 'M02', 'constructor_params': {'modulus': 4, 'residue': 2}},
                {'shard_id': 'M03', 'constructor_params': {'modulus': 4, 'residue': 3}},
            ]))
        j1, _ = check_proposal(root, p_good)
        j2, _ = check_proposal(root, p_good)
        check('deterministic judge output', json.dumps(j1, sort_keys=True) == json.dumps(j2, sort_keys=True))

    finally:
        shutil.rmtree(td, ignore_errors=True)

    print('DECOMPOSITION-SELFTEST %s (%d checks)' % ('OK' if ok else 'BROKEN', count))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--proposal')
    ap.add_argument('--out', help='write judge JSON to this path')
    ap.add_argument('--json', action='store_true', help='print judge JSON to stdout')
    ap.add_argument('--decision-json', action='store_true',
                    help='print canonical decision-only JSON (for dual-path comparison)')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.proposal:
        ap.error('--proposal is required unless --selftest is given')
    judge, code = check_proposal(os.path.abspath(args.root), args.proposal)
    if args.decision_json:
        text = json.dumps(decision_view(judge), ensure_ascii=False, sort_keys=True,
                          separators=(',', ':')) + '\n'
        if args.out:
            out_path = os.path.abspath(args.out)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
        sys.stdout.buffer.write(text.encode('utf-8'))
        return code
    text = json.dumps(judge, ensure_ascii=False, indent=2) + '\n'
    if args.out:
        out_path = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
    if args.json:
        sys.stdout.write(text)
    else:
        print('DECOMPOSITION %s failed_check=%s detail=%s' % (
            judge['state'], judge.get('failed_check'), judge.get('detail')))
    return code


if __name__ == '__main__':
    sys.exit(main())