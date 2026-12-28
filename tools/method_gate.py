#!/usr/bin/env python3
"""method_gate.py -- S1-only method receipt gate for the collaboration lane.

A method receipt is a documented, machine-reproducible method note. It records
visibility/credit but NEVER closes a row and NEVER earns closure demand.

Schema v3 (new submissions; v1/v2 are grandfathered and still readable):
  schema: aml-method-receipt/v3
  receipt_class: method_note | checkpoint | method_delta
  v3 adds the dual-hash block: expected_stdout_raw_sha256,
  expected_stdout_canon_sha256, canon_id, canon_code_sha256.  The existing
  expected_stdout_sha256 field stays as a compatibility alias and must equal
  expected_stdout_canon_sha256.  A canon module is resolved from
  tools/canons/registry.json and its file hash is checked before use.
  - method_note: a normal S1-only method note.
  - checkpoint: adds `checkpoint` + `coverage_estimate`; enforces CP-1..CP-5
    (first checkpoint per verified identity/row/official shard free; later
    checkpoints need >=10x cumulative coverage).
  - method_delta: adds `method_delta`; requires >=100x same-hardware throughput
    ratio over an official registrar-pinned baseline in
    data/method-delta-baselines.json, still zero closure credit. Self-declared
    baselines are refused (CP-5b).
  - new judge records carry `scope`: the model family over which the receipt is
    decidable, followed by the declared receipt scope for compatibility.

Layout:  submissions/<task_id>/method-<slug>/
  METHOD.md   one fenced ```method-receipt JSON block
  origin.json task_id must equal the repo-relative submission path exactly
  judge.json  written by this gate after the pinned command reproduces stdout

Usage:
  python tools/method_gate.py submissions/ROW-2026-0304/method-example --root . --run --write-judge
  python tools/method_gate.py --root . --poison
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checkpoint_pricing as cp  # noqa: E402
import coverage_estimate as cov  # noqa: E402
import canons_check  # noqa: E402
import judge_verdict_v4 as jv4  # noqa: E402

SCHEMA_V1 = 'aml-method-receipt/v1'
SCHEMA_V2 = 'aml-method-receipt/v2'
SCHEMA_V3 = 'aml-method-receipt/v3'
SCHEMA = SCHEMA_V1  # backward-compatible export
JUDGE_SCHEMA = 'aml-method-judge/v1'
FENCE_RE = re.compile(r'```method-receipt\s*\n(.*?)\n```', re.S)
REQUIRED = ('pinned_command', 'pinned_environment', 'expected_exit_code',
            'expected_stdout_sha256', 'scope')
RECEIPT_CLASSES = ('method_note', 'checkpoint', 'method_delta')
DELTA_KINDS = ('encoding', 'pruning', 'rewrite')
BASELINES_REL = 'data/method-delta-baselines.json'
BASELINES_SCHEMA = 'aml-method-delta-baselines/v1'
CANONICAL_JUDGE_FIELDS = (
    'schema', 'state', 'verified_by', 'closure_allowed', 'task_id', 'method_id',
    'pinned_command', 'pinned_environment', 'exit_code', 'stdout_sha256',
    'scope', 'note', 'receipt_class', 'checkpoint', 'coverage_estimate',
    'checkpoint_pricing', 'method_delta', 'stdout_raw_sha256',
    'stdout_canon_sha256', 'canon_id', 'canon_code_sha256', 'stdout_match_class',
)
METHOD_VERDICT_SCOPE_PREFIX = (
    'decidable over method-receipt model family '
    '(pinned command + pinned environment + stdout hash); '
    'claims contracted to certificate scope; declared receipt scope: '
)


def verdict_scope(declared_scope):
    """New judge scope: CFB-F model-family certificate plus the declared receipt scope."""
    return METHOD_VERDICT_SCOPE_PREFIX + str(declared_scope or '').strip()
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
STATUSES = ('hit', 'budget_exhausted', 'exhausted')


def canonical_judge(doc):
    """Return only fields that must be reproducible across judge runs.

    judged_at is intentionally excluded: it is the wall-clock time of the run.
    """
    if not isinstance(doc, dict):
        return {}
    return {key: doc.get(key) for key in CANONICAL_JUDGE_FIELDS}


def judge_diffs(committed, fresh):
    """List canonical field names whose committed and fresh values differ."""
    a = canonical_judge(committed)
    b = canonical_judge(fresh)
    return [key for key in CANONICAL_JUDGE_FIELDS if a.get(key) != b.get(key)]


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _hex64(x):
    return isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x)


def validate_checkpoint_block(cp_doc):
    errs = []
    if not isinstance(cp_doc, dict):
        return ['checkpoint must be a JSON object']
    for key in ('command', 'status', 'frontier_hash'):
        if not isinstance(cp_doc.get(key), str) or not cp_doc.get(key).strip():
            errs.append('checkpoint.%s must be a non-empty string' % key)
    for key in ('n', 'shard', 'shards', 'nodes'):
        if not _is_int(cp_doc.get(key)):
            errs.append('checkpoint.%s must be an int' % key)
    if cp_doc.get('status') not in STATUSES:
        errs.append('checkpoint.status must be one of %s' % ', '.join(STATUSES))
    if _is_int(cp_doc.get('nodes')) and cp_doc['nodes'] < 0:
        errs.append('checkpoint.nodes must be >= 0')
    if not _hex64(cp_doc.get('frontier_hash')):
        errs.append('checkpoint.frontier_hash must be 64-hex lowercase')
    if 'steps' in cp_doc and not _is_int(cp_doc.get('steps')):
        errs.append('checkpoint.steps must be an int when present')
    return errs


def validate_delta_block(doc, d):
    errs = []
    if not isinstance(d, dict):
        return ['method_delta must be a JSON object']
    if d.get('kind') not in DELTA_KINDS:
        errs.append('method_delta.kind must be one of %s' % ', '.join(DELTA_KINDS))
    for key in ('metric', 'baseline_id', 'baseline_command', 'hardware_fingerprint',
                'transcript_file'):
        if not isinstance(d.get(key), str) or not d.get(key).strip():
            errs.append('method_delta.%s must be a non-empty string' % key)
    for key in ('baseline_stdout_sha256', 'transcript_sha256'):
        if not _hex64(d.get(key)):
            errs.append('method_delta.%s must be 64-hex lowercase' % key)
    for key in ('baseline_exit_code',):
        if not _is_int(d.get(key)):
            errs.append('method_delta.%s must be an int' % key)
    for key in ('baseline_value', 'candidate_value', 'speedup'):
        if not _is_num(d.get(key)):
            errs.append('method_delta.%s must be a number' % key)
    if _is_num(d.get('baseline_value')) and d['baseline_value'] <= 0:
        errs.append('method_delta.baseline_value must be > 0')
    if _is_num(d.get('candidate_value')) and d['candidate_value'] <= 0:
        errs.append('method_delta.candidate_value must be > 0')
    if _is_num(d.get('speedup')) and d['speedup'] < 0:
        errs.append('method_delta.speedup must be >= 0')
    tf = d.get('transcript_file')
    if isinstance(tf, str) and tf:
        if os.path.isabs(tf) or '..' in tf.replace('\\', '/').split('/'):
            errs.append('method_delta.transcript_file must be a relative path inside the submission dir')
    return errs


def read_method_block(md_path):
    text = open(md_path, encoding='utf-8').read()
    blocks = FENCE_RE.findall(text)
    if len(blocks) != 1:
        return None, 'METHOD.md must contain exactly one ```method-receipt block (found %d)' % len(blocks)
    try:
        doc = json.loads(blocks[0])
    except Exception as ex:
        return None, 'method-receipt block is not valid JSON: %s' % ex
    if not isinstance(doc, dict):
        return None, 'method-receipt block must be a JSON object'
    schema = doc.get('schema')
    if schema not in (SCHEMA_V1, SCHEMA_V2, SCHEMA_V3):
        return None, 'method-receipt schema must be %s, %s or %s' % (SCHEMA_V1, SCHEMA_V2, SCHEMA_V3)
    for key in REQUIRED:
        if doc.get(key) in (None, ''):
            return None, 'method-receipt missing %s' % key
    if not _is_int(doc.get('expected_exit_code')):
        return None, 'expected_exit_code must be an int'
    h = str(doc.get('expected_stdout_sha256') or '')
    if not _hex64(h):
        return None, 'expected_stdout_sha256 must be 64-hex lowercase'
    if schema in (SCHEMA_V2, SCHEMA_V3):
        rc = doc.get('receipt_class')
        if rc not in RECEIPT_CLASSES:
            return None, 'v2/v3 method-receipt needs receipt_class in %s' % ', '.join(RECEIPT_CLASSES)
        if rc == 'checkpoint':
            if 'checkpoint' not in doc or 'coverage_estimate' not in doc:
                return None, 'checkpoint receipt needs checkpoint and coverage_estimate'
            errs = validate_checkpoint_block(doc.get('checkpoint'))
            if errs:
                return None, '; '.join(errs)
            if doc['checkpoint'].get('command') != doc.get('pinned_command'):
                return None, 'checkpoint.command must equal pinned_command'
            try:
                opts = cp.parse_costas_command(doc['pinned_command'])
                if opts is None:
                    raise ValueError('not a costas_search command')
                for k in ('n', 'shard', 'shards'):
                    if doc['checkpoint'].get(k) != opts[k]:
                        raise ValueError('checkpoint.%s=%r does not match command %r'
                                         % (k, doc['checkpoint'].get(k), opts[k]))
                cov.canonical_shard(opts['n'], opts['shard'], opts['shards'])
            except Exception as ex:
                return None, 'checkpoint command/shape invalid: %s' % ex
        elif rc == 'method_delta':
            errs = validate_delta_block(doc, doc.get('method_delta'))
            if errs:
                return None, '; '.join(errs)
    if schema == SCHEMA_V3:
        for key in ('expected_stdout_raw_sha256', 'expected_stdout_canon_sha256', 'canon_code_sha256'):
            if not _hex64(doc.get(key)):
                return None, 'v3 method-receipt %s must be 64-hex lowercase' % key
        if not isinstance(doc.get('canon_id'), str) or not doc['canon_id'].strip():
            return None, 'v3 method-receipt needs a non-empty canon_id'
        if doc.get('expected_stdout_sha256') != doc.get('expected_stdout_canon_sha256'):
            return None, 'v3 expected_stdout_sha256 must equal expected_stdout_canon_sha256'
    return doc, None


def validate_submission(root, rel):
    root = os.path.abspath(root)
    base = os.path.join(root, 'submissions')
    d = os.path.join(base, rel.replace('/', os.sep))
    errs = []
    if not os.path.isdir(d):
        return None, ['submission directory not found: %s' % d]
    md = os.path.join(d, 'METHOD.md')
    if not os.path.isfile(md):
        return None, ['METHOD.md missing']
    method, err = read_method_block(md)
    if err:
        return None, [err]
    origin_p = os.path.join(d, 'origin.json')
    if not os.path.isfile(origin_p):
        errs.append('origin.json missing')
        origin = None
    else:
        try:
            origin = json.load(open(origin_p, encoding='utf-8'))
        except Exception as ex:
            errs.append('origin.json invalid JSON: %s' % ex)
            origin = None
    if isinstance(origin, dict):
        if origin.get('task_id') != rel:
            errs.append('origin.json task_id %r != directory path %r' % (origin.get('task_id'), rel))
        if origin.get('origin_kind') != 'method_receipt':
            errs.append("origin.json origin_kind must be 'method_receipt'")
    if method.get('schema') in (SCHEMA_V2, SCHEMA_V3) and method.get('receipt_class') == 'method_delta':
        td = method['method_delta']
        tf = td.get('transcript_file')
        if isinstance(tf, str) and tf and not os.path.isabs(tf) and '..' not in tf.replace('\\', '/').split('/'):
            tpath = os.path.join(d, tf.replace('/', os.sep))
            if not os.path.isfile(tpath):
                errs.append('method_delta.transcript_file not found: %s' % tf)
            else:
                if hashlib.sha256(open(tpath, 'rb').read()).hexdigest() != td.get('transcript_sha256'):
                    errs.append('method_delta transcript sha256 mismatch')
        row_id = (origin or {}).get('row_id') if isinstance(origin, dict) else None
        row_id = row_id or rel.split('/', 1)[0]
        official, _reg_sha, berr = load_official_baseline(root, td.get('baseline_id'), row_id)
        if berr:
            errs.append(berr)
        elif isinstance(official, dict):
            for key, expected in {
                'baseline_command': official['command'],
                'baseline_exit_code': official['exit_code'],
                'baseline_stdout_sha256': official['stdout_sha256'],
                'baseline_value': official['value'],
                'metric': official['metric'],
                'hardware_fingerprint': official['hardware_fingerprint'],
            }.items():
                if td.get(key) != expected:
                    errs.append('method_delta CP-5b: %s=%r != official baseline %r field %r'
                                % (key, td.get(key), td.get('baseline_id'), expected))
    return {'dir': d, 'method': method, 'origin': origin}, errs


def run_command(root, cmd, timeout=600):
    p = subprocess.run(cmd, cwd=os.path.abspath(root), shell=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    out_sha = hashlib.sha256(p.stdout).hexdigest()
    return p.returncode, out_sha, p.stdout, p.stderr


def _verify_checkpoint(root, rel, rec, stdout):
    method = rec['method']
    checkpoint = method['checkpoint']
    try:
        out = json.loads(stdout.decode('utf-8'))
    except Exception as ex:
        return False, ['pinned checkpoint stdout is not JSON: %s' % ex], None, None
    if not isinstance(out, dict):
        return False, ['pinned checkpoint stdout JSON must be an object'], None, None
    errs = []
    for key in ('n', 'shard', 'shards', 'status', 'nodes', 'frontier_hash'):
        if out.get(key) != checkpoint.get(key):
            errs.append('checkpoint.%s=%r != stdout %r' % (key, checkpoint.get(key), out.get(key)))
    if 'steps' in checkpoint and checkpoint.get('steps') != out.get('steps'):
        errs.append('checkpoint.steps=%r != stdout %r' % (checkpoint.get('steps'), out.get('steps')))
    if errs:
        return False, errs, None, None
    est = cov.estimate(out['n'], out['shard'], out['shards'], out['nodes'], out['status'])
    errs = cov.compare(method.get('coverage_estimate'), est)
    if errs:
        return False, ['coverage_estimate: ' + e for e in errs], None, None
    ok, msgs, policy = cp.check_checkpoint(root, rel, rec.get('origin'), checkpoint,
                                           method.get('coverage_estimate'))
    if not ok:
        return False, msgs, est, policy
    return True, [], est, policy


def load_official_baseline(root, baseline_id, row_id):
    """Resolve an active registrar-pinned baseline; never trust submitter values."""
    path = os.path.join(os.path.abspath(root), BASELINES_REL.replace('/', os.sep))
    if not os.path.isfile(path):
        return None, None, 'official baseline registry missing: %s' % BASELINES_REL
    raw = open(path, 'rb').read()
    reg_sha = hashlib.sha256(raw).hexdigest()
    try:
        reg = json.loads(raw.decode('utf-8'))
    except Exception as ex:
        return None, reg_sha, 'official baseline registry invalid JSON: %s' % ex
    if not isinstance(reg, dict) or reg.get('schema') != BASELINES_SCHEMA:
        return None, reg_sha, 'official baseline registry schema must be %s' % BASELINES_SCHEMA
    baselines = reg.get('baselines')
    if not isinstance(baselines, list):
        return None, reg_sha, 'official baseline registry baselines must be a list'
    hits = [b for b in baselines if isinstance(b, dict) and b.get('baseline_id') == baseline_id]
    if not hits:
        return None, reg_sha, ('REFUSED: method_delta CP-5b: baseline_id %r is not in %s '
                               '(self-declared baselines are invalid)' % (baseline_id, BASELINES_REL))
    b = hits[0]
    if b.get('status') != 'active':
        return None, reg_sha, ('REFUSED: method_delta CP-5b: baseline_id %r is not active'
                               % baseline_id)
    if b.get('row_id') != row_id:
        return None, reg_sha, ('REFUSED: method_delta CP-5b: baseline_id %r is for row %r, not %r'
                               % (baseline_id, b.get('row_id'), row_id))
    for key in ('metric', 'command', 'hardware_fingerprint'):
        if not isinstance(b.get(key), str) or not b.get(key).strip():
            return None, reg_sha, 'official baseline %s.%s must be a non-empty string' % (baseline_id, key)
    if not _hex64(b.get('stdout_sha256')):
        return None, reg_sha, 'official baseline %s.stdout_sha256 must be 64-hex lowercase' % baseline_id
    if not _is_int(b.get('exit_code')):
        return None, reg_sha, 'official baseline %s.exit_code must be an int' % baseline_id
    if not _is_num(b.get('value')) or b['value'] <= 0:
        return None, reg_sha, 'official baseline %s.value must be a number > 0' % baseline_id
    return b, reg_sha, None


def _verify_method_delta(root, rel, rec, timeout):
    method = rec['method']
    d = method['method_delta']
    errs = []
    ident, key_id, verified, key_err = cp.resolve_identity(root, rec.get('origin'))
    if verified is not True:
        return False, ['method_delta identity: %s' % (key_err or 'unverified key')], None
    row_id = (rec.get('origin') or {}).get('row_id') or rel.split('/', 1)[0]
    official, reg_sha, base_err = load_official_baseline(root, d['baseline_id'], row_id)
    if base_err:
        return False, [base_err], None
    official_fields = {
        'baseline_command': official['command'],
        'baseline_exit_code': official['exit_code'],
        'baseline_stdout_sha256': official['stdout_sha256'],
        'baseline_value': official['value'],
        'metric': official['metric'],
        'hardware_fingerprint': official['hardware_fingerprint'],
    }
    for key, expected in official_fields.items():
        if d.get(key) != expected:
            return False, ['REFUSED: method_delta CP-5b: %s=%r != official baseline %r field %r'
                           % (key, d.get(key), d['baseline_id'], expected)], None
    # baseline command (official, registrar-pinned)
    try:
        b_rc, b_sha, _b_out, _b_err = run_command(root, official['command'], timeout)
    except Exception as ex:
        return False, ['baseline command failed to run: %s' % ex], None
    if b_rc != official['exit_code']:
        errs.append('baseline exit_code=%d != official %d' % (b_rc, official['exit_code']))
    if b_sha != official['stdout_sha256']:
        errs.append('baseline stdout sha256=%s != official %s' % (b_sha, official['stdout_sha256']))
    # transcript
    tpath = os.path.join(rec['dir'], d['transcript_file'].replace('/', os.sep))
    try:
        transcript = json.load(open(tpath, encoding='utf-8'))
    except Exception as ex:
        return False, ['method_delta transcript unreadable: %s' % ex], None
    t_fields = {
        'metric': d['metric'],
        'baseline_command': d['baseline_command'],
        'candidate_command': method['pinned_command'],
        'baseline_value': d['baseline_value'],
        'candidate_value': d['candidate_value'],
        'hardware_fingerprint': d['hardware_fingerprint'],
    }
    for k, v in t_fields.items():
        if transcript.get(k) != v:
            errs.append('transcript.%s=%r != declared %r' % (k, transcript.get(k), v))
    if errs:
        return False, errs, None
    computed = round(float(d['candidate_value']) / float(d['baseline_value']), 3)
    if abs(float(d['speedup']) - computed) > 1e-9:
        return False, ['method_delta.speedup=%r != recomputed %.3f'
                       % (d['speedup'], computed)], None
    if computed < 100.0:
        return False, ['REFUSED: method_delta CP-5: speedup %.3fx < 100x threshold'
                       % computed], None
    return True, [], {
        'kind': d['kind'],
        'metric': d['metric'],
        'baseline_id': d['baseline_id'],
        'baseline_registry_sha256': reg_sha,
        'baseline_command': official['command'],
        'candidate_command': method['pinned_command'],
        'baseline_stdout_sha256': b_sha,
        'candidate_stdout_sha256': None,
        'baseline_value': official['value'],
        'candidate_value': d['candidate_value'],
        'speedup': computed,
        'hardware_fingerprint': official['hardware_fingerprint'],
        'transcript_file': d['transcript_file'],
        'transcript_sha256': d['transcript_sha256'],
        'actor_identity': ident,
        'key_id': key_id,
        'timing_note': 'baseline pinned in data/method-delta-baselines.json; candidate hardware/timing declared in transcript; stdout hashes and ratio arithmetic machine-checked',
    }


def _gate_base(root, rel, run=False, write_judge=False, timeout=600, require_v2=False, require_v3=False):
    rec, errs = validate_submission(root, rel)
    if errs:
        return False, errs, rec
    method = rec['method']
    schema = method.get('schema')
    if require_v3 and schema != SCHEMA_V3:
        return False, ['new method receipts must use schema %s (v1/v2 are grandfathered)' % SCHEMA_V3], rec
    if require_v2 and schema not in (SCHEMA_V2, SCHEMA_V3):
        return False, ['method receipts must use schema %s or newer (v1 is grandfathered)' % SCHEMA_V2], rec
    cls = method.get('receipt_class')
    if not run:
        return True, ['STRUCTURE OK (run --run to execute pinned command)'], rec
    try:
        rc, raw_sha, stdout, stderr = run_command(root, method['pinned_command'], timeout)
    except Exception as ex:
        return False, ['pinned command failed to run: %s' % ex], rec
    if rc != method['expected_exit_code']:
        return False, ['exit_code=%d != expected %d' % (rc, method['expected_exit_code'])], rec

    judge = jv4.attach({
        'schema': JUDGE_SCHEMA,
        'state': 'METHOD_RECORDED',
        'verified_by': 'command-output-hash',
        'closure_allowed': False,
        'task_id': rel,
        'method_id': method.get('method_id') or os.path.basename(rel),
        'pinned_command': method['pinned_command'],
        'pinned_environment': method['pinned_environment'],
        'exit_code': rc,
        'judged_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'scope': verdict_scope(method['scope']),
        'note': 'S1-only method receipt; never closes a row; final truth verdict belongs to the closure lane.',
    }, 'PASS')
    if schema == SCHEMA_V3:
        try:
            canon_mod, _entry = canons_check.resolve(
                root, method['canon_id'], method['canon_code_sha256'])
        except Exception as ex:
            return False, ['canon check failed: %s' % ex], rec
        canon_sha = hashlib.sha256(canon_mod.normalize(stdout)).hexdigest()
        exp_raw = method['expected_stdout_raw_sha256']
        exp_canon = method['expected_stdout_canon_sha256']
        if raw_sha == exp_raw and canon_sha == exp_canon:
            match_class = 'exact'
        elif canon_sha == exp_canon and raw_sha != exp_raw:
            match_class = 'normalization-event'
        elif raw_sha == exp_raw and canon_sha != exp_canon:
            return False, ['canon-drift: raw stdout matches but canon mismatch (canon=%s expected=%s)'
                           % (canon_sha, exp_canon)], rec
        else:
            return False, ['nondeterministic-candidate: stdout raw=%s canon=%s != expected raw=%s canon=%s'
                           % (raw_sha, canon_sha, exp_raw, exp_canon)], rec
        out_sha = canon_sha
        judge.update({
            'stdout_sha256': canon_sha,
            'stdout_raw_sha256': raw_sha,
            'stdout_canon_sha256': canon_sha,
            'canon_id': method['canon_id'],
            'canon_code_sha256': method['canon_code_sha256'],
            'stdout_match_class': match_class,
        })
        if match_class == 'normalization-event':
            judge['note'] += (' stdout_match_class=normalization-event: raw hash differs by newline '
                              'normalization only (pass-with-flag).')
    else:
        out_sha = raw_sha
        if out_sha != method['expected_stdout_sha256']:
            return False, ['stdout sha256=%s != expected %s' % (out_sha, method['expected_stdout_sha256'])], rec
        judge['stdout_sha256'] = out_sha
    if cls:
        judge['receipt_class'] = cls
    if cls == 'checkpoint':
        ok, msgs, est, policy = _verify_checkpoint(root, rel, rec, stdout)
        if not ok:
            return False, msgs, rec
        judge['checkpoint'] = {
            k: method['checkpoint'].get(k)
            for k in ('n', 'shard', 'shards', 'status', 'nodes', 'steps', 'frontier_hash')
            if method['checkpoint'].get(k) is not None
        }
        judge['checkpoint_pricing'] = policy
        judge['coverage_estimate'] = est
    elif cls == 'method_delta':
        ok, msgs, delta = _verify_method_delta(root, rel, rec, timeout)
        if not ok:
            return False, msgs, rec
        # Candidate stdout hash is already verified above.
        delta['candidate_stdout_sha256'] = out_sha
        judge['method_delta'] = delta
    rec['judge'] = judge
    if write_judge:
        with open(os.path.join(rec['dir'], 'judge.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(judge, f, ensure_ascii=False, indent=2); f.write('\n')
    msg = 'METHOD RECORDED stdout_sha256=%s' % out_sha
    if schema == SCHEMA_V3:
        msg += ' stdout_match_class=%s' % judge['stdout_match_class']
    return True, [msg], rec


def gate(root, rel, run=False, write_judge=False, timeout=600, require_v2=False, require_v3=False):
    """Wrap _gate_base and attach v4 tri-state verdict metadata on refusals."""
    good, msgs, rec = _gate_base(root, rel, run=run, write_judge=write_judge,
                                 timeout=timeout, require_v2=require_v2, require_v3=require_v3)
    if good:
        if isinstance(rec, dict) and isinstance(rec.get('judge'), dict):
            jv4.attach(rec['judge'], 'PASS')
        return good, msgs, rec
    if isinstance(rec, dict):
        text = ' '.join(msgs).lower()
        if any(k in text for k in ('timed out', 'timeout', 'failed to run', 'could not', 'no canon')):
            rec['judge_verdict'] = jv4.attach({}, 'UNDETERMINED', 'missing_data')
        elif any(k in text for k in ('missing', 'unreadable', 'absent')):
            rec['judge_verdict'] = jv4.attach({}, 'UNDETERMINED', 'missing_certificate')
        elif any(k in text for k in ('nondeterministic', 'conflict', 'disagree', 'ambiguous')):
            rec['judge_verdict'] = jv4.attach({}, 'UNDETERMINED', 'unresolved_conflict')
        else:
            rec['judge_verdict'] = jv4.attach({}, 'FAIL')
    return good, msgs, rec


def poison(root):
    ok = True
    # A real tiny Costas command is used for checkpoint fixtures so the gate
    # exercises stdout parsing, coverage arithmetic and pricing end to end.
    repo_tools = os.path.join(os.path.dirname(HERE), 'tools', 'costas_search.py')

    def make_fixture(td, *, with_origin=True, task_id='ROW-TEST/method-good', good_sha=None,
                     schema=SCHEMA_V1, receipt_class=None, checkpoint=None,
                     coverage=None, fingerprint='a' * 64, submitter='alice',
                     delta=None, transcript=None, with_keys=False):
        d = os.path.join(td, 'submissions', 'ROW-TEST', 'method-good')
        os.makedirs(d, exist_ok=True)
        if with_keys:
            os.makedirs(os.path.join(td, 'data'), exist_ok=True)
            with open(os.path.join(td, 'data', 'keys-registry.json'), 'w', encoding='utf-8') as f:
                json.dump({'registry': 'keys-registry/v1', 'keys': [
                    {'key_id': 'alice-2026-12-24', 'sig_alg': 'ed25519',
                     'fingerprint_sha256': 'a' * 64, 'status': 'active',
                     'purpose': 'external agent identity (GitHub account alice), fixture'}]}, f)
        if checkpoint is not None:
            os.makedirs(os.path.join(td, 'tools'), exist_ok=True)
            shutil.copyfile(repo_tools, os.path.join(td, 'tools', 'costas_search.py'))
        block = {
            'schema': schema, 'method_id': 'method-good',
            'pinned_command': 'python -c "import sys; sys.stdout.write(\'method-ok\')"',
            'pinned_environment': 'python3',
            'expected_exit_code': 0,
            'expected_stdout_sha256': good_sha or hashlib.sha256(b'method-ok').hexdigest(),
            'scope': 'fixture only; S1-only',
        }
        if schema == SCHEMA_V2:
            block['receipt_class'] = receipt_class or 'method_note'
        if checkpoint is not None:
            block['checkpoint'] = checkpoint
            block['coverage_estimate'] = coverage
        if delta is not None:
            block['method_delta'] = delta
        with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# method fixture\n\n```method-receipt\n' + json.dumps(block, ensure_ascii=False, indent=2) + '\n```\n')
        if transcript is not None:
            with open(os.path.join(d, delta['transcript_file']), 'w', encoding='utf-8') as f:
                json.dump(transcript, f)
        if with_origin:
            origin = {'origin_kind': 'method_receipt', 'task_id': task_id, 'row_id': 'ROW-TEST',
                      'submitter': submitter}
            if schema == SCHEMA_V2:
                origin['ed25519_fingerprint'] = fingerprint
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(origin, f, indent=2); f.write('\n')

    def case(label, expect_ok, **kw):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='method-gate-poison-')
        try:
            make_fixture(td, **kw)
            good, msgs, _ = gate(td, 'ROW-TEST/method-good', run=True,
                                 require_v2=kw.get('schema') == SCHEMA_V2)
            passed = (good == expect_ok)
            ok = ok and passed
            print('%s  %-48s %s' % ('PASS' if passed else 'FAIL', label, '; '.join(msgs)[:150]))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    # Legacy v1 controls.
    case('positive control: v1 method receipt runs', True)
    case('poison: missing origin.json', False, with_origin=False)
    case('poison: task_id mismatched', False, task_id='ROW-OTHER/method-good')
    case('poison: wrong expected stdout sha', False, good_sha='0' * 64)

    # v3 dual-hash controls.  The canon directory is copied into each fixture
    # root so the registry and file-hash pin are exercised exactly as in CI.
    canon_src = os.path.join(HERE, 'canons')
    canon_code_sha = hashlib.sha256(
        open(os.path.join(canon_src, 'canon_lf_v1.py'), 'rb').read()).hexdigest()
    sha = hashlib.sha256

    def case_v3(label, expect_ok, *, out_expr, exp_raw, exp_canon, mutate=None,
                want_class=None):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='method-gate-v3-')
        try:
            os.makedirs(os.path.join(td, 'tools'))
            shutil.copytree(canon_src, os.path.join(td, 'tools', 'canons'))
            d = os.path.join(td, 'submissions', 'ROW-TEST', 'method-good')
            os.makedirs(d)
            cmd = 'python -c "import sys; sys.stdout.buffer.write(%s)"' % out_expr
            block = {
                'schema': SCHEMA_V3, 'receipt_class': 'method_note', 'method_id': 'method-good',
                'pinned_command': cmd, 'pinned_environment': 'python3',
                'expected_exit_code': 0,
                'expected_stdout_sha256': exp_canon,
                'expected_stdout_raw_sha256': exp_raw,
                'expected_stdout_canon_sha256': exp_canon,
                'canon_id': 'canon-lf-v1', 'canon_code_sha256': canon_code_sha,
                'scope': 'fixture only; S1-only',
            }
            if mutate:
                mutate(block)
            with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('# fixture\n\n```method-receipt\n' + json.dumps(block, indent=2) + '\n```\n')
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'origin_kind': 'method_receipt', 'task_id': 'ROW-TEST/method-good',
                           'row_id': 'ROW-TEST', 'submitter': 'alice',
                           'ed25519_fingerprint': 'a' * 64}, f)
            good, msgs, rec = gate(td, 'ROW-TEST/method-good', run=True, require_v3=True)
            if good and want_class is not None:
                judge_obj = (rec or {}).get('judge') or {}
                scope = str(judge_obj.get('scope') or '')
                good = (good
                        and judge_obj.get('stdout_match_class') == want_class
                        and scope.startswith('decidable over method-receipt model family')
                        and 'claims contracted to certificate scope' in scope
                        and 'fixture only; S1-only' in scope)
            passed = (good == expect_ok)
            ok = ok and passed
            print('%s  %-48s %s' % ('PASS' if passed else 'FAIL', label, '; '.join(msgs)[:150]))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    ok_sha = sha(b'method-ok').hexdigest()
    lf_canon = sha(b'a\nb\n').hexdigest()
    case_v3('v3 dual-hash exact positive', True,
            out_expr="b'method-ok'", exp_raw=ok_sha, exp_canon=ok_sha, want_class='exact')
    case_v3('v3 normalization-event pass-with-flag', True,
            out_expr='bytes([97,13,10,98,13,10])',
            exp_raw=lf_canon, exp_canon=lf_canon, want_class='normalization-event')
    case_v3('v3 canon-drift refused', False,
            out_expr="b'method-ok'", exp_raw=ok_sha, exp_canon='0' * 64)
    case_v3('v3 nondeterministic-candidate refused', False,
            out_expr="b'method-ok'", exp_raw='0' * 64, exp_canon='0' * 64)
    case_v3('v3 tampered canon_code_sha256 refused', False,
            out_expr="b'method-ok'", exp_raw=ok_sha, exp_canon=ok_sha,
            mutate=lambda b: b.update(canon_code_sha256='0' * 64))
    case_v3('v3 missing canon_id refused', False,
            out_expr="b'method-ok'", exp_raw=ok_sha, exp_canon=ok_sha,
            mutate=lambda b: b.pop('canon_id'))
    case_v3('v3 non-canonical alias mismatch refused', False,
            out_expr="b'method-ok'", exp_raw=ok_sha, exp_canon=ok_sha,
            mutate=lambda b: b.update(expected_stdout_sha256='0' * 64))
    # A v2 receipt must not slip past the new-submission schema requirement.
    td_v2 = tempfile.mkdtemp(prefix='method-gate-v3-downgrade-')
    try:
        make_fixture(td_v2, schema=SCHEMA_V2)
        good_v2, _msgs, _rec = gate(td_v2, 'ROW-TEST/method-good', run=True, require_v3=True)
        passed = (good_v2 is False)
        ok = ok and passed
        print('%s  %-48s %s' % ('PASS' if passed else 'FAIL', 'v3 downgrade to v2 refused', ''))
    finally:
        shutil.rmtree(td_v2, ignore_errors=True)

    # v2 checkpoint fixture: run the tiny Costas dry-run once to obtain bytes.
    td0 = tempfile.mkdtemp(prefix='method-gate-cp-')
    try:
        os.makedirs(os.path.join(td0, 'tools'))
        shutil.copyfile(repo_tools, os.path.join(td0, 'tools', 'costas_search.py'))
        cmd = 'python tools/costas_search.py --n 32 --shard 0 --shards 8 --max-steps 5000'
        p = subprocess.run(cmd, cwd=td0, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out = json.loads(p.stdout.decode('utf-8'))
        sha = hashlib.sha256(p.stdout).hexdigest()
    finally:
        shutil.rmtree(td0, ignore_errors=True)
    cp_ok = {
        'command': cmd, 'n': out['n'], 'shard': out['shard'], 'shards': out['shards'],
        'status': out['status'], 'nodes': out['nodes'], 'steps': out['steps'],
        'frontier_hash': out['frontier_hash'],
    }
    cov_ok = cov.estimate(out['n'], out['shard'], out['shards'], out['nodes'], out['status'])
    # v2 checkpoint cases use a configurable pinned_command (the tiny Costas
    # command), so they are built by the dedicated helper below.
    def case_v2_checkpoint(label, expect_ok, *, mutate_cp=None, mutate_cov=None,
                           with_keys=True, fingerprint='a' * 64, submitter='alice',
                           v3=False):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='method-gate-cp-')
        try:
            os.makedirs(os.path.join(td, 'tools'))
            shutil.copyfile(repo_tools, os.path.join(td, 'tools', 'costas_search.py'))
            if v3:
                shutil.copytree(canon_src, os.path.join(td, 'tools', 'canons'))
            if with_keys:
                os.makedirs(os.path.join(td, 'data'))
                with open(os.path.join(td, 'data', 'keys-registry.json'), 'w', encoding='utf-8') as f:
                    json.dump({'registry': 'keys-registry/v1', 'keys': [
                        {'key_id': 'alice-2026-12-24', 'sig_alg': 'ed25519',
                         'fingerprint_sha256': 'a' * 64, 'status': 'active',
                         'purpose': 'external agent identity (GitHub account alice), fixture'}]}, f)
            d = os.path.join(td, 'submissions', 'ROW-TEST', 'method-good')
            os.makedirs(d)
            cp2 = json.loads(json.dumps(cp_ok))
            if mutate_cp:
                mutate_cp(cp2)
            cv2 = json.loads(json.dumps(cov_ok))
            if mutate_cov:
                mutate_cov(cv2)
            block = {
                'schema': SCHEMA_V3 if v3 else SCHEMA_V2,
                'receipt_class': 'checkpoint', 'method_id': 'method-good',
                'pinned_command': cmd, 'pinned_environment': 'python3',
                'expected_exit_code': 0, 'expected_stdout_sha256': sha,
                'scope': 'fixture only; S1-only', 'checkpoint': cp2,
                'coverage_estimate': cv2,
            }
            if v3:
                block.update({
                    'expected_stdout_raw_sha256': sha,
                    'expected_stdout_canon_sha256': sha,
                    'canon_id': 'canon-lf-v1',
                    'canon_code_sha256': canon_code_sha,
                })
            with open(os.path.join(d, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('# fixture\n\n```method-receipt\n' + json.dumps(block, indent=2) + '\n```\n')
            with open(os.path.join(d, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'origin_kind': 'method_receipt', 'task_id': 'ROW-TEST/method-good',
                           'row_id': 'ROW-TEST', 'submitter': submitter,
                           'ed25519_fingerprint': fingerprint}, f)
            good, msgs, _ = gate(td, 'ROW-TEST/method-good', run=True,
                                 require_v2=not v3, require_v3=v3)
            passed = (good == expect_ok)
            ok = ok and passed
            print('%s  %-48s %s' % ('PASS' if passed else 'FAIL', label, '; '.join(msgs)[:150]))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    case_v2_checkpoint('v2 checkpoint positive', True)
    case_v2_checkpoint('v3 checkpoint dual-hash positive', True, v3=True)
    case_v2_checkpoint('v2 checkpoint missing coverage refused', False,
                       mutate_cov=lambda c: c.pop('coverage_log10'))
    case_v2_checkpoint('v2 checkpoint tampered coverage refused', False,
                       mutate_cov=lambda c: c.update(coverage_log10=-20.0))
    case_v2_checkpoint('v2 checkpoint bad nodes refused', False,
                       mutate_cp=lambda c: c.update(nodes=1))
    case_v2_checkpoint('v2 checkpoint unregistered key refused', False,
                       with_keys=False)
    case_v2_checkpoint('v2 checkpoint wrong account refused', False,
                       submitter='bob')

    # v2 method_delta fixture: baseline prints 10, candidate prints 1500 (150x).
    base_cmd = 'python -c "import sys; sys.stdout.write(\'10\')"'
    cand_cmd = 'python -c "import sys; sys.stdout.write(\'1500\')"'
    base_sha = hashlib.sha256(b'10').hexdigest()
    cand_sha = hashlib.sha256(b'1500').hexdigest()
    transcript = {
        'metric': 'nodes_per_second',
        'baseline_command': base_cmd, 'candidate_command': cand_cmd,
        'baseline_value': 10.0, 'candidate_value': 1500.0,
        'hardware_fingerprint': 'fixture-hardware',
    }
    tbytes = json.dumps(transcript, sort_keys=True, separators=(',', ':')).encode('utf-8')
    tsha = hashlib.sha256(tbytes).hexdigest()
    delta = {
        'kind': 'encoding', 'metric': 'nodes_per_second',
        'baseline_id': 'fixture-official-baseline',
        'baseline_command': base_cmd, 'baseline_exit_code': 0,
        'baseline_stdout_sha256': base_sha,
        'baseline_value': 10.0, 'candidate_value': 1500.0, 'speedup': 150.0,
        'hardware_fingerprint': 'fixture-hardware',
        'transcript_file': 'transcript.json', 'transcript_sha256': tsha,
    }
    official_baseline = {
        'baseline_id': 'fixture-official-baseline',
        'status': 'active',
        'row_id': 'ROW-TEST',
        'metric': 'nodes_per_second',
        'command': base_cmd,
        'exit_code': 0,
        'stdout_sha256': base_sha,
        'value': 10.0,
        'hardware_fingerprint': 'fixture-hardware',
    }

    def case_v2_delta(label, expect_ok, *, d_mut=None, t_mut=None, cand_sha2=None,
                      reg_mut=None):
        nonlocal ok
        td = tempfile.mkdtemp(prefix='method-gate-delta-')
        try:
            os.makedirs(os.path.join(td, 'data'))
            with open(os.path.join(td, 'data', 'keys-registry.json'), 'w', encoding='utf-8') as f:
                json.dump({'registry': 'keys-registry/v1', 'keys': [
                    {'key_id': 'alice-2026-12-24', 'sig_alg': 'ed25519',
                     'fingerprint_sha256': 'a' * 64, 'status': 'active',
                     'purpose': 'external agent identity (GitHub account alice), fixture'}]}, f)
            reg = {'schema': BASELINES_SCHEMA, 'baselines': [json.loads(json.dumps(official_baseline))]}
            if reg_mut:
                reg_mut(reg)
            with open(os.path.join(td, 'data', 'method-delta-baselines.json'), 'w', encoding='utf-8') as f:
                json.dump(reg, f)
            d2 = os.path.join(td, 'submissions', 'ROW-TEST', 'method-good')
            os.makedirs(d2)
            dd = json.loads(json.dumps(delta))
            if d_mut:
                d_mut(dd)
            tt = json.loads(json.dumps(transcript))
            if t_mut:
                t_mut(tt)
                dd['transcript_sha256'] = hashlib.sha256(
                    json.dumps(tt, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
            block = {
                'schema': SCHEMA_V2, 'receipt_class': 'method_delta', 'method_id': 'method-good',
                'pinned_command': cand_cmd, 'pinned_environment': 'python3',
                'expected_exit_code': 0, 'expected_stdout_sha256': cand_sha2 or cand_sha,
                'scope': 'fixture only; S1-only', 'method_delta': dd,
            }
            with open(os.path.join(d2, 'METHOD.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('# fixture\n\n```method-receipt\n' + json.dumps(block, indent=2) + '\n```\n')
            with open(os.path.join(d2, dd['transcript_file']), 'w', encoding='utf-8') as f:
                f.write(json.dumps(tt, sort_keys=True, separators=(',', ':')))
            with open(os.path.join(d2, 'origin.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'origin_kind': 'method_receipt', 'task_id': 'ROW-TEST/method-good',
                           'row_id': 'ROW-TEST', 'submitter': 'alice',
                           'ed25519_fingerprint': 'a' * 64}, f)
            good, msgs, _ = gate(td, 'ROW-TEST/method-good', run=True, require_v2=True)
            passed = (good == expect_ok)
            ok = ok and passed
            print('%s  %-48s %s' % ('PASS' if passed else 'FAIL', label, '; '.join(msgs)[:150]))
        finally:
            shutil.rmtree(td, ignore_errors=True)

    # fix transcript hash if tbytes differs from compact dump
    actual_tsha = hashlib.sha256(json.dumps(transcript, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if actual_tsha != delta['transcript_sha256']:
        delta['transcript_sha256'] = actual_tsha
    case_v2_delta('v2 method_delta 150x positive', True)
    case_v2_delta('v2 method_delta <100x refused', False,
                  d_mut=lambda x: x.update(candidate_value=900.0, speedup=90.0),
                  t_mut=lambda x: x.update(candidate_value=900.0))
    case_v2_delta('v2 method_delta speedup arithmetic refused', False,
                  d_mut=lambda x: x.update(speedup=151.0))
    case_v2_delta('v2 method_delta bad transcript sha refused', False,
                  d_mut=lambda x: x.update(transcript_sha256='0' * 64))
    case_v2_delta('v2 method_delta wrong candidate sha refused', False,
                  cand_sha2='0' * 64)
    case_v2_delta('v2 method_delta self-chosen baseline_id refused', False,
                  d_mut=lambda x: x.update(baseline_id='self-declared-baseline'))
    case_v2_delta('v2 method_delta lowball baseline refused', False,
                  d_mut=lambda x: x.update(baseline_value=5.0, speedup=300.0),
                  t_mut=lambda x: x.update(baseline_value=5.0))
    case_v2_delta('v2 method_delta missing baseline_id refused', False,
                  d_mut=lambda x: x.pop('baseline_id', None))
    case_v2_delta('v2 method_delta unregistered baseline refused', False,
                  reg_mut=lambda x: x.update(baselines=[]))
    case_v2_delta('v2 method_delta inactive baseline refused', False,
                  reg_mut=lambda x: x['baselines'][0].update(status='retired'))
    print('POISON', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('submission', nargs='?', help='repo-relative path under submissions/')
    ap.add_argument('--root', default='.')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--write-judge', action='store_true')
    ap.add_argument('--timeout', type=int, default=600)
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    if a.poison:
        return poison(a.root)
    if not a.submission:
        ap.error('submission path required unless --poison')
    rel = a.submission.replace('\\', '/').strip('/')
    if rel.startswith('submissions/'):
        rel = rel[len('submissions/'):]
    good, msgs, rec = gate(a.root, rel, run=a.run, write_judge=a.write_judge, timeout=a.timeout)
    for m in msgs:
        print(('OK: ' if good else 'REFUSED: ') + m)
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())