#!/usr/bin/env python3
"""decomposition_check_alt.py -- independent second decision oracle.

Required by the dual-path promotion amendment: a judgment-class checker may not
receive terminal rights from a single implementation.  This module recomputes
the decomposition decision (C1..C7) without importing decomposition_check.py.

Independence choices:
  * residue-class spaces are compared by enumerating the first value v in [0, n)
    rather than by the primary's CRT/gcd predicate;
  * residue inclusion is checked as finite-set inclusion over range(n), not by
    divisibility of moduli;
  * internal spaces are immutable tuples rather than dictionaries.

The canonical `--decision-json` view is byte-compatible with
`decomposition_check.py --decision-json`; prose `detail` strings are intentionally
outside the comparison because they are not a decision.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys

SCHEMA = 'aml-decomposition-proposal/v1'
DECISION_SCHEMA = 'aml-decomposition-decision/v1'
ROW_RE = re.compile(r'^ROW-\d{4}-\d{4}$')
PROPOSAL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$')
SHARD_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,40}$')
GH_ACCOUNT_RE = re.compile(r'GitHub account ([A-Za-z0-9_.-]+)', re.I)
DATE_SUFFIX_RE = re.compile(r'^(.*?)(?:-github-account)?-\d{4}-\d{2}-\d{2}$')
TERMINAL = ('VERIFIED', 'FALSIFIED', 'CLOSED')
CHECKS = ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7')
RATIO_BOUND = 8
CONSTRUCTORS = ('residue_first_value', 'prefix_interval', 'explicit_enum')


class Refused(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_hex64(x):
    if not isinstance(x, str) or len(x) != 64:
        return False
    return all(c in '0123456789abcdef' for c in x.lower())


def _sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def _sha_file(path):
    with open(path, 'rb') as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _json_obj(path, code='C0'):
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except Exception as exc:
        raise Refused(code, 'cannot read JSON %s: %s' % (path, exc))


def _canonical(elem):
    return json.dumps(elem, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def _raise(code, message):
    raise Refused(code, message)


# ------------------------------------------------------------------ spaces
# Tuple forms:
#   ('all', n)
#   ('res', n, modulus, residue)
#   ('int', lo, hi)
#   ('set', frozenset_of_canonical_keys, values_dict)

def _space_size(space):
    kind = space[0]
    if kind == 'all':
        return math.factorial(space[1])
    if kind == 'res':
        _, n, mod, residue = space
        first_count = sum(1 for v in range(n) if v % mod == residue)
        return first_count * math.factorial(n - 1)
    if kind == 'int':
        return space[2] - space[1]
    if kind == 'set':
        return len(space[1])
    _raise('C6', 'unknown internal space %r' % (kind,))


def _element_in_space(elem, space):
    kind = space[0]
    if kind == 'all':
        n = space[1]
        if not isinstance(elem, list) or len(elem) != n:
            return False
        return all(_is_int(x) for x in elem) and sorted(elem) == list(range(n))
    if kind == 'res':
        _, n, mod, residue = space
        if not _element_in_space(elem, ('all', n)):
            return False
        return elem[0] % mod == residue
    if kind == 'set':
        return _canonical(elem) in space[1]
    return False


def _space_subset(child, parent):
    ck, pk = child[0], parent[0]
    if ck == 'set':
        return all(_element_in_space(obj, parent) for obj in child[2].values())
    if ck == 'int':
        return pk == 'int' and parent[1] <= child[1] and child[2] <= parent[2]
    if ck == 'all':
        return pk == 'all' and child[1] == parent[1]
    if ck == 'res':
        _, cn, cm, cr = child
        if pk == 'all':
            return cn == parent[1]
        if pk == 'res':
            _, pn, pm, pr = parent
            if cn != pn:
                return False
            # Exact finite-set inclusion over first values, deliberately not a
            # modulus-divisibility shortcut.
            return all((v % cm != cr) or (v % pm == pr) for v in range(cn))
        return False
    return False


def _spaces_disjoint(a, b):
    ak, bk = a[0], b[0]
    if ak == 'res' and bk == 'res':
        if a[1] != b[1]:
            return True
        _, n, am, ar = a
        _, _, bm, br = b
        return not any(v % am == ar and v % bm == br for v in range(n))
    if ak == 'int' and bk == 'int':
        return a[2] <= b[1] or b[2] <= a[1]
    if ak == 'set' and bk == 'set':
        return a[1].isdisjoint(b[1])
    # Match the primary's conservative answer for mixed/non-first-residue spaces.
    return False


# ------------------------------------------------------------------ loaders

def _official_doc(root, row_id):
    path = os.path.join(root, 'docs', 'COMPUTE-%s.md' % row_id)
    if not os.path.isfile(path):
        _raise('C5', 'official compute doc not found: docs/COMPUTE-%s.md' % row_id)
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except OSError as exc:
        _raise('C5', 'cannot read official compute doc: %s' % exc)
    nm = re.search(r'--n\s+(\d+)', text)
    sm = re.search(r'--shards\s+(\d+)', text)
    if not nm or not sm:
        _raise('C5', 'compute doc missing --n / --shards template')
    n = int(nm.group(1))
    count = int(sm.group(1))
    if n < 2 or count < 2:
        _raise('C5', 'compute doc has invalid n/shards (%r/%r)' % (n, count))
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
        match = re.search(r'\{([^}]*)\}', cells[2])
        if not match:
            continue
        parts = [p.strip() for p in match.group(1).split(',') if p.strip()]
        try:
            values = sorted(int(p) for p in parts)
        except ValueError:
            _raise('C5', 'unparseable first-value set for %s' % sid)
        if not (0 <= idx < count):
            _raise('C5', 'shard %s index %d outside 0..%d' % (sid, idx, count - 1))
        expected = sorted(v for v in range(n) if v % count == idx)
        if values != expected:
            _raise('C5', 'shard %s first-value set %r != expected %r' % (sid, values, expected))
        if sid in shards:
            _raise('C5', 'duplicate official shard id %s' % sid)
        shards[sid] = ('res', n, count, idx)
    if len(shards) != count:
        _raise('C5', 'expected %d official shards, parsed %d' % (count, len(shards)))
    return {'n': n, 'count': count, 'shards': shards, 'ids': set(shards)}


def _row_state(root, row_id):
    if not isinstance(row_id, str) or not ROW_RE.match(row_id):
        _raise('C0', 'row_id must match ROW-YYYY-NNNN')
    path = os.path.join(root, 'rows', row_id + '.json')
    if not os.path.isfile(path):
        _raise('C2', 'row file not found: rows/%s.json' % row_id)
    doc = _json_obj(path, 'C2')
    if not isinstance(doc, dict):
        _raise('C2', 'row file is not a JSON object')
    cert = doc.get('certificate_status')
    state = cert.get('state') if isinstance(cert, dict) else doc.get('state')
    if not isinstance(state, str) or not state.strip():
        _raise('C2', 'row certificate_status.state missing')
    if state.strip().upper() in TERMINAL:
        _raise('C2', 'target row is in terminal state %s' % state)
    return state


def _identity(root, author):
    fp = str(author.get('ed25519_fingerprint') or '').strip().lower()
    account = str(author.get('github_account') or '').strip().lower()
    if not _is_hex64(fp):
        _raise('C1', 'author.ed25519_fingerprint must be 64-hex lowercase')
    if not account:
        _raise('C1', 'author.github_account must be non-empty')
    path = os.path.join(root, 'data', 'keys-registry.json')
    if not os.path.isfile(path):
        _raise('C1', 'keys-registry missing')
    doc = _json_obj(path, 'C1')
    keys = doc.get('keys', []) if isinstance(doc, dict) else []
    for key in keys:
        if not isinstance(key, dict):
            continue
        if str(key.get('fingerprint_sha256') or '').strip().lower() != fp:
            continue
        if key.get('status') != 'active':
            _raise('C1', 'key %s is not active' % key.get('key_id'))
        if key.get('sig_alg') != 'ed25519':
            _raise('C1', 'key %s is not an ed25519 key' % key.get('key_id'))
        purpose = str(key.get('purpose') or '')
        match = GH_ACCOUNT_RE.search(purpose)
        if match:
            ident = match.group(1).lower()
        else:
            match2 = DATE_SUFFIX_RE.match(str(key.get('key_id') or ''))
            ident = (match2.group(1) if match2 else str(key.get('key_id') or '')).lower()
        if ident != account:
            _raise('C1', 'author.github_account %r does not match key account %r' % (account, ident))
        return ident
    _raise('C1', 'author.ed25519_fingerprint %s is not in active keys-registry' % fp)


def _safe_path(root, rel):
    if not isinstance(rel, str) or not rel.strip():
        _raise('C3', 'elements_path must be a non-empty string')
    norm = rel.replace('\\', '/')
    if norm.startswith('/') or os.path.isabs(rel) or '..' in norm.split('/'):
        _raise('C3', 'elements_path must be repo-relative without ..')
    root_real = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root_real, norm))
    try:
        common = os.path.commonpath([root_real, full])
    except ValueError:
        common = ''
    if common != root_real:
        _raise('C3', 'elements_path escapes repository root')
    if not os.path.isfile(full):
        _raise('C3', 'elements file not found: %s' % rel)
    return full


def _load_explicit(root, params):
    if not isinstance(params, dict):
        _raise('C3', 'constructor_params must be an object')
    rel = params.get('elements_path')
    want = str(params.get('elements_sha256') or '').strip().lower()
    if not _is_hex64(want):
        _raise('C3', 'explicit_enum requires 64-hex elements_sha256')
    path = _safe_path(root, rel)
    got = _sha_file(path)
    if got != want:
        _raise('C3', 'elements_sha256 mismatch: file=%s declared=%s' % (got, want))
    try:
        with open(path, encoding='utf-8') as handle:
            doc = json.load(handle)
    except Exception as exc:
        _raise('C3', 'elements file is not valid JSON: %s' % exc)
    elements = doc.get('elements') if isinstance(doc, dict) else doc
    if not isinstance(elements, list):
        _raise('C3', 'elements file must be array or {"elements": [...]}')
    if 'count' in params:
        if not _is_int(params['count']) or params['count'] != len(elements):
            _raise('C3', 'explicit_enum count mismatch')
    values = {}
    for idx, elem in enumerate(elements):
        key = _canonical(elem)
        if key in values:
            _raise('C3', 'explicit elements file has duplicate element at %d' % idx)
        values[key] = elem
    return ('set', frozenset(values), values)


def _validate_params(root, constructor, params):
    if not isinstance(params, dict):
        _raise('C3', 'constructor_params must be an object')
    if constructor == 'residue_first_value':
        mod, residue = params.get('modulus'), params.get('residue')
        if not _is_int(mod) or mod < 1:
            _raise('C3', 'residue_first_value requires integer modulus >= 1')
        if not _is_int(residue) or not (0 <= residue < mod):
            _raise('C3', 'residue_first_value requires residue in [0, modulus)')
        return ('res', mod, residue)
    if constructor == 'prefix_interval':
        lo, hi = params.get('lo'), params.get('hi')
        if not _is_int(lo) or not _is_int(hi) or lo < 0 or hi <= lo:
            _raise('C3', 'prefix_interval requires integers 0 <= lo < hi')
        return ('int', lo, hi)
    if constructor == 'explicit_enum':
        return ('set',) + _load_explicit(root, params)[1:]
    _raise('C3', 'constructor %r not in whitelist %s' % (constructor, ', '.join(CONSTRUCTORS)))


def _validate_shape(doc):
    if not isinstance(doc, dict):
        _raise('C0', 'proposal must be a JSON object')
    if doc.get('schema') != SCHEMA:
        _raise('C0', 'schema must be %s' % SCHEMA)
    pid = doc.get('proposal_id')
    if not isinstance(pid, str) or not PROPOSAL_ID_RE.match(pid):
        _raise('C0', 'proposal_id invalid')
    rid = doc.get('row_id')
    if not isinstance(rid, str) or not ROW_RE.match(rid):
        _raise('C0', 'row_id invalid')
    author = doc.get('author')
    if not isinstance(author, dict):
        _raise('C0', 'author must be an object')
    if not isinstance(author.get('github_account'), str) or not author['github_account'].strip():
        _raise('C0', 'author.github_account must be non-empty')
    if not _is_hex64(author.get('ed25519_fingerprint')):
        _raise('C0', 'author.ed25519_fingerprint invalid')
    if not isinstance(doc.get('constructor'), str) or not doc['constructor'].strip():
        _raise('C0', 'constructor must be non-empty')
    if not isinstance(doc.get('partition_of'), str) or not doc['partition_of'].strip():
        _raise('C0', 'partition_of must be non-empty')
    shards = doc.get('shards')
    if not isinstance(shards, list):
        _raise('C0', 'shards must be an array')
    for idx, shard in enumerate(shards):
        if not isinstance(shard, dict):
            _raise('C0', 'shards[%d] must be an object' % idx)
        sid = shard.get('shard_id')
        if not isinstance(sid, str) or not SHARD_ID_RE.match(sid):
            _raise('C0', 'shards[%d].shard_id invalid' % idx)
        if not isinstance(shard.get('constructor_params'), dict):
            _raise('C0', 'shards[%d].constructor_params must be an object' % idx)
    if 'timestamp' in doc and not isinstance(doc['timestamp'], str):
        _raise('C0', 'timestamp must be a string when present')


def _resolve_target(root, row_id, partition_of):
    official = _official_doc(root, row_id)
    n = official['n']
    if partition_of == 'whole_space':
        return ('all', n), official, 'whole_space'
    if isinstance(partition_of, str) and partition_of.startswith('refine:'):
        parent_id = partition_of.split(':', 1)[1]
        if parent_id not in official['shards']:
            _raise('C5', 'refine parent %r is not an official shard' % parent_id)
        return official['shards'][parent_id], official, parent_id
    _raise('C5', 'partition_of must be whole_space or refine:<official_shard_id>')


def _as_space(prepared, n):
    if prepared[0] == 'res':
        return ('res', n, prepared[1], prepared[2])
    if prepared[0] == 'int':
        return prepared
    return prepared  # ('set', keys, values)


def evaluate(root, proposal_path):
    root = os.path.abspath(root)
    path = proposal_path if os.path.isabs(proposal_path) else os.path.join(root, proposal_path)
    checks = {code: 'NOT_RUN' for code in CHECKS}
    try:
        with open(path, 'rb') as handle:
            raw = handle.read()
        proposal_sha = _sha_bytes(raw)
    except OSError:
        return {
            'schema': DECISION_SCHEMA, 'proposal_sha256': None, 'state': 'REFUSED',
            'failed_check': 'C0', 'checks': checks,
        }, 2

    doc = None
    active = None
    try:
        try:
            doc = json.loads(raw.decode('utf-8'))
        except Exception as exc:
            _raise('C0', 'proposal is not valid JSON: %s' % exc)
        _validate_shape(doc)

        active = 'C1'
        _identity(root, doc['author'])
        checks['C1'] = 'PASS'

        active = 'C2'
        _row_state(root, doc['row_id'])
        checks['C2'] = 'PASS'

        active = 'C3'
        ctor = doc['constructor']
        if ctor not in CONSTRUCTORS:
            _raise('C3', 'constructor %r not in whitelist' % ctor)
        prepared = [_validate_params(root, ctor, s['constructor_params'])
                    for s in doc['shards']]
        checks['C3'] = 'PASS'

        active = 'C5'
        target, official, target_id = _resolve_target(root, doc['row_id'], doc['partition_of'])
        target_size = _space_size(target)
        ids = [s['shard_id'] for s in doc['shards']]
        if len(set(ids)) != len(ids):
            _raise('C5', 'duplicate shard_id in proposal')
        collision = sorted(set(ids) & official['ids'])
        if collision:
            _raise('C5', 'shard_id collides with official shard(s): %s' % ', '.join(collision))
        spaces = []
        for shard, prep in zip(doc['shards'], prepared):
            sid = shard['shard_id']
            space = _as_space(prep, official['n'])
            if space[0] == 'int':
                if not (0 <= space[1] < space[2] <= target_size):
                    _raise('C5', 'interval shard %s outside target size %d' % (sid, target_size))
            elif space[0] == 'set':
                for obj in space[2].values():
                    if not _element_in_space(obj, target):
                        _raise('C5', 'shard %s contains element outside target space' % sid)
            else:
                if not _space_subset(space, target):
                    _raise('C5', 'shard %s is not contained in target %s' % (sid, target_id))
            spaces.append(space)
        checks['C5'] = 'PASS'

        active = 'C4'
        sizes = [_space_size(sp) for sp in spaces]
        total = sum(sizes)
        if total != target_size:
            _raise('C4a', 'sum(|Si|)=%d != |target|=%d' % (total, target_size))
        for i in range(len(spaces)):
            for j in range(i + 1, len(spaces)):
                if not _spaces_disjoint(spaces[i], spaces[j]):
                    _raise('C4b', '%s ∩ %s != ∅' % (ids[i], ids[j]))
        checks['C4'] = 'PASS'

        active = 'C6'
        for sid, size in zip(ids, sizes):
            if not _is_int(size) or size < 0:
                _raise('C6', 'shard %s has invalid size' % sid)
        if target_size <= 0:
            _raise('C6', 'target space has non-positive size')
        checks['C6'] = 'PASS'

        active = 'C7'
        if len(spaces) < 2:
            _raise('C7', 'decomposition requires at least 2 shards')
        min_size, max_size = min(sizes), max(sizes)
        if min_size <= 0:
            _raise('C7', 'empty shard (min size 0)')
        if max_size > RATIO_BOUND * min_size:
            _raise('C7', 'max_min_ratio > %d' % RATIO_BOUND)
        checks['C7'] = 'PASS'

        return {
            'schema': DECISION_SCHEMA,
            'proposal_sha256': proposal_sha,
            'state': 'VALIDATED',
            'failed_check': None,
            'checks': checks,
        }, 0
    except Refused as exc:
        base = exc.code[:2] if exc.code.startswith('C4') else exc.code
        if base in checks:
            checks[base] = 'FAIL'
        return {
            'schema': DECISION_SCHEMA,
            'proposal_sha256': proposal_sha,
            'state': 'REFUSED',
            'failed_check': exc.code,
            'checks': checks,
        }, (2 if exc.code == 'C0' else 1)


def selftest():
    checks = 0

    def ok(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            raise Refused('SELFTEST', 'failed: %s' % label)

    # n=4: mod 3 residue 1 is {1}; mod 5 residue 3 is {3}; CRT-compatible mod 1
    # but disjoint over range(4).
    ok(_spaces_disjoint(('res', 4, 3, 1), ('res', 4, 5, 3)), 'finite-n edge')
    ok(_spaces_disjoint(('res', 4, 4, 0), ('res', 4, 4, 2)), 'distinct residue')
    ok(not _spaces_disjoint(('res', 4, 4, 0), ('res', 4, 4, 0)), 'same residue')
    ok(_space_size(('res', 4, 3, 1)) == 6, 'residue size')
    print('DECOMPOSITION_ALT_SELFTEST_PASS cases=%d' % checks)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Independent decomposition decision oracle')
    parser.add_argument('--root', default='.')
    parser.add_argument('--proposal')
    parser.add_argument('--decision-json', action='store_true')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.proposal:
        parser.error('--proposal is required unless --selftest is given')
    decision, code = evaluate(os.path.abspath(args.root), args.proposal)
    if args.decision_json:
        text = json.dumps(decision, ensure_ascii=False, sort_keys=True,
                          separators=(',', ':')) + '\n'
        sys.stdout.buffer.write(text.encode('utf-8'))
    else:
        print('DECOMPOSITION_ALT %s failed_check=%s' % (
            decision['state'], decision.get('failed_check')))
    return code


if __name__ == '__main__':
    sys.exit(main())