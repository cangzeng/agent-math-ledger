#!/usr/bin/env python3
"""LEAN-AXIOM-PIN / LEAN-CLAIM-KEY audit.

Verifies the rulebook §Z/§AA boundary without needing a Lean toolchain:

  * a new EXT-FC judge record must carry `lean_judge_schema = aml-lean-judge/v3`;
  * legacy records without it are grandfathered only for the seven cards
    listed in data/lean-axiom-policy.json (four CLOSED, three ARTIFACT_STATED);
  * every v3 record's file-derived pins (Statement.lean, claim signature,
    claim type, claim key = type + sorted axioms, helper .lean sources,
    Proof.lean, probe input) recompute from bytes;
  * lean_axioms is a sorted subset of the Lean core three, its canonical hash
    matches, axioms.txt agrees, and the raw output / command provenance is
    present for every CLOSED record.

Usage:
  python tools/lean_axiom_pin_check.py --root .
  python tools/lean_axiom_pin_check.py --selftest
  python tools/lean_axiom_pin_check.py --poison
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

try:
    from canons.canon_lf_v1 import normalize as _canon_lf
except Exception:  # imported from repository root
    from tools.canons.canon_lf_v1 import normalize as _canon_lf

SCHEMA = 'aml-lean-judge/v3'
POLICY_SCHEMA = 'aml-lean-axiom-policy/v2'
CLAIM_KEY_SCHEMA = 'aml-lean-claim-key/v1'
CORE_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
PROBE_NAME = '__aml_axiom_probe__.lean'
HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
AX_DEP_RE = re.compile(r"^\s*'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]\s*$")
AX_NONE_RE = re.compile(r"^\s*'([^']+)'\s+does not depend on any axioms\s*$")
DEFAULT_GRANDFATHERED = {
    'EXT-FC-0040': 'ARTIFACT_STATED',
    'EXT-FC-0066': 'ARTIFACT_STATED',
    'EXT-FC-0077': 'ARTIFACT_STATED',
    'EXT-FC-0074': 'CLOSED',
    'EXT-FC-0075': 'CLOSED',
    'EXT-FC-0089': 'CLOSED',
    'EXT-FC-0090': 'CLOSED',
}


def sha(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b or b'').hexdigest()


def sha_canon_file(path):
    with open(path, 'rb') as f:
        return sha_bytes(_canon_lf(f.read()))


def canon_axioms_hash(axioms):
    return sha(json.dumps(sorted(set(axioms)), ensure_ascii=False, separators=(',', ':')))


def claim_key_sha(type_sha, axioms):
    ax = sorted(set(axioms))
    payload = json.dumps({
        'schema': CLAIM_KEY_SCHEMA,
        'type_sha256': type_sha,
        'axioms': ax,
        'axioms_sha256': canon_axioms_hash(ax),
    }, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return sha(payload)


def parse_axioms_text(text):
    hits = []
    for raw in (text or '').splitlines():
        line = raw.rstrip('\r')
        m = AX_DEP_RE.match(line)
        if m:
            hits.append(sorted(set(x.strip() for x in m.group(2).split(',') if x.strip())))
            continue
        m = AX_NONE_RE.match(line)
        if m:
            hits.append([])
    if len(hits) != 1:
        return None
    return hits[0]


def theorem_identifier(pr, target):
    pat = re.compile(
        r"^\s*theorem\s+([A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)*)"
        r"\s*:\s*%s\b" % re.escape(target), re.M)
    m = pat.search(pr)
    if not m:
        return None
    name = m.group(1)
    if '.' in name:
        return name
    stack = []
    for line in pr[:m.start()].splitlines():
        s = line.strip()
        nm = re.match(r"^namespace\s+([A-Za-z_][A-Za-z0-9_'.]*)\s*$", s)
        em = re.match(r"^end(?:\s+([A-Za-z_][A-Za-z0-9_'.]*))?\s*$", s)
        if nm:
            stack.append(nm.group(1))
        elif em and stack:
            if em.group(1):
                if stack[-1] == em.group(1) or stack[-1].endswith('.' + em.group(1)):
                    stack.pop()
            else:
                stack.pop()
    return '.'.join(stack + [name]) if stack else name


def probe_bytes(pr, qname):
    lines = [line for line in pr.splitlines()
             if not re.match(r"^\s*#print axioms\b", line)]
    text = '\n'.join(lines).rstrip() + '\n\n#print axioms ' + qname + '\n'
    return _canon_lf(text.encode('utf-8'))


def aux_sha(sub):
    entries = []
    for name in sorted(os.listdir(sub)):
        p = os.path.join(sub, name)
        if (name.endswith('.lean') and name not in
                ('Statement.lean', 'Proof.lean', 'lakefile.lean', PROBE_NAME)
                and os.path.isfile(p)):
            entries.append([name, sha_canon_file(p)])
    return sha(json.dumps(entries, ensure_ascii=False, separators=(',', ':')))


def target_body_sha(st_text):
    m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', st_text, re.M)
    if not m:
        return None, None
    body = st_text[m.end():].split('#check')[0].strip()
    return m.group(1), sha(body)


def load_policy(root):
    p = os.path.join(root, 'data', 'lean-axiom-policy.json')
    if not os.path.isfile(p):
        return None, ['data/lean-axiom-policy.json missing']
    try:
        d = json.load(open(p, encoding='utf-8'))
    except ValueError as ex:
        return None, ['data/lean-axiom-policy.json invalid JSON: %s' % ex]
    errs = []
    if not isinstance(d, dict):
        return None, ['data/lean-axiom-policy.json must be an object']
    if d.get('schema') != POLICY_SCHEMA:
        errs.append('policy.schema=%r != %s' % (d.get('schema'), POLICY_SCHEMA))
    if d.get('judge_schema') != SCHEMA:
        errs.append('policy.judge_schema=%r != %s' % (d.get('judge_schema'), SCHEMA))
    if set(d.get('core_axioms') or []) != CORE_AXIOMS:
        errs.append('policy.core_axioms != Lean core three')
    ck = d.get('claim_key')
    if not isinstance(ck, dict) or ck.get('schema') != CLAIM_KEY_SCHEMA:
        errs.append('policy.claim_key missing or schema != %s' % CLAIM_KEY_SCHEMA)
    elif ck.get('proof_body_in_key') is not False:
        errs.append('policy.claim_key.proof_body_in_key must be false')
    g = d.get('grandfathered_legacy_cards')
    if not isinstance(g, dict) or g != DEFAULT_GRANDFATHERED:
        errs.append('policy.grandfathered_legacy_cards drifted from the seven pre-pin cards')
    return d, errs


def validate_v3(root, card_id, sub, judge, cards):
    errs = []
    st_p = os.path.join(sub, 'Statement.lean')
    if not os.path.isfile(st_p):
        return ['%s: Statement.lean missing' % card_id]
    st_text = open(st_p, encoding='utf-8', errors='replace').read()
    target, target_sha = target_body_sha(st_text)
    if not target:
        return ['%s: Statement.lean has no def <name> : Prop :=' % card_id]
    for k in ('lean_target_sha256', 'lean_statement_sha256', 'lean_claim_sha256',
              'lean_claim_type_sha256', 'lean_aux_sha256'):
        if not isinstance(judge.get(k), str) or not HEX64_RE.match(judge.get(k) or ''):
            errs.append('%s: judge.%s missing or not 64-hex' % (card_id, k))
    if judge.get('lean_target_sha256') != target_sha:
        errs.append('%s: lean_target_sha256 recompute mismatch' % card_id)
    m = re.search(r'^\s*def\s+([A-Za-z_][A-Za-z0-9_\']*)\s*:\s*Prop\s*:=', st_text, re.M)
    end = st_text.find('#check', m.end())
    claim = st_text[m.start():(end if end != -1 else len(st_text))].strip()
    claim_sha = sha_bytes(_canon_lf(claim.encode('utf-8')))
    if judge.get('lean_claim_sha256') != claim_sha:
        errs.append('%s: lean_claim_sha256 recompute mismatch' % card_id)
    type_text = st_text[m.end():(end if end != -1 else len(st_text))].strip()
    type_sha = sha_bytes(_canon_lf(type_text.encode('utf-8')))
    if judge.get('lean_claim_type_sha256') != type_sha:
        errs.append('%s: lean_claim_type_sha256 recompute mismatch' % card_id)
    if judge.get('lean_statement_sha256') != sha_canon_file(st_p):
        errs.append('%s: lean_statement_sha256 recompute mismatch' % card_id)
    if judge.get('lean_aux_sha256') != aux_sha(sub):
        errs.append('%s: lean_aux_sha256 recompute mismatch' % card_id)
    card = cards.get(card_id)
    if card is not None:
        if not isinstance(judge.get('lean_target_sha256'), str):
            errs.append('%s: card exists but judge target hash missing' % card_id)
    state = judge.get('state')
    pr_p = os.path.join(sub, 'Proof.lean')
    need_proof = state == 'CLOSED' or judge.get('lean_proof_sha256') is not None
    if need_proof:
        if not os.path.isfile(pr_p):
            errs.append('%s: Proof.lean missing for %s' % (card_id, state))
        else:
            pr_text = open(pr_p, encoding='utf-8', errors='replace').read()
            for k in ('lean_proof_sha256', 'lean_axiom_probe_sha256',
                      'lean_claim_key_sha256',
                      'lean_axioms_sha256', 'lean_axiom_output_sha256'):
                if not isinstance(judge.get(k), str) or not HEX64_RE.match(judge.get(k) or ''):
                    errs.append('%s: judge.%s missing or not 64-hex' % (card_id, k))
            if judge.get('lean_proof_sha256') != sha_canon_file(pr_p):
                errs.append('%s: lean_proof_sha256 recompute mismatch' % card_id)
            qname = theorem_identifier(pr_text, target)
            if not qname:
                errs.append('%s: Proof.lean has no theorem for target %s' % (card_id, target))
            elif judge.get('lean_axiom_probe_sha256') != sha_bytes(probe_bytes(pr_text, qname)):
                errs.append('%s: lean_axiom_probe_sha256 recompute mismatch' % card_id)
            ax = judge.get('lean_axioms')
            if not isinstance(ax, list) or not all(isinstance(a, str) for a in ax):
                errs.append('%s: lean_axioms missing or not a string list' % card_id)
            else:
                if sorted(ax) != ax or len(set(ax)) != len(ax):
                    errs.append('%s: lean_axioms not sorted/unique' % card_id)
                extra = set(ax) - CORE_AXIOMS
                if extra:
                    errs.append('%s: lean_axioms outside core three: %s'
                                % (card_id, ', '.join(sorted(extra))))
                if judge.get('lean_axioms_sha256') != canon_axioms_hash(ax):
                    errs.append('%s: lean_axioms_sha256 canonical hash mismatch' % card_id)
                if judge.get('lean_claim_key_sha256') != claim_key_sha(type_sha, ax):
                    errs.append('%s: lean_claim_key_sha256 recompute mismatch' % card_id)
            ax_p = os.path.join(sub, 'axioms.txt')
            if not os.path.isfile(ax_p):
                errs.append('%s: axioms.txt missing for S2 submission' % card_id)
            else:
                declared = parse_axioms_text(open(ax_p, encoding='utf-8', errors='replace').read())
                if declared is None:
                    errs.append('%s: axioms.txt invalid (need exactly one #print axioms line)'
                                % card_id)
                elif isinstance(ax, list) and declared != sorted(ax):
                    errs.append('%s: axioms.txt disagrees with judge.lean_axioms' % card_id)
            cmd = judge.get('lean_axiom_cmd')
            if cmd not in ('lake env lean ' + PROBE_NAME, 'lean ' + PROBE_NAME):
                errs.append('%s: lean_axiom_cmd missing or non-canonical' % card_id)
    return errs


def audit(root):
    root = os.path.abspath(root)
    policy, errs = load_policy(root)
    stats = {'cards': 0, 'legacy': 0, 'legacy_closed': 0, 'legacy_stated': 0,
             'v3': 0, 'v3_closed': 0, 'violations': 0}
    cards = {}
    cards_doc = os.path.join(root, 'external-deepmind', 'cards.json')
    if os.path.isfile(cards_doc):
        try:
            doc = json.load(open(cards_doc, encoding='utf-8'))
            cards = {c.get('card_id'): c for c in doc.get('cards', [])}
        except ValueError:
            errs.append('external-deepmind/cards.json invalid JSON')
    subs = os.path.join(root, 'submissions')
    if os.path.isdir(subs):
        for name in sorted(os.listdir(subs)):
            if not name.startswith('EXT-FC-'):
                continue
            d = os.path.join(subs, name)
            if not os.path.isdir(d):
                continue
            judge_path = None
            for jf in ('judge.json', 'acceptance_check_output.json'):
                p = os.path.join(d, jf)
                if os.path.isfile(p):
                    judge_path = p
                    break
            if judge_path is None:
                continue
            stats['cards'] += 1
            try:
                judge = json.load(open(judge_path, encoding='utf-8'))
            except ValueError as ex:
                errs.append('%s: judge JSON invalid: %s' % (name, ex))
                continue
            schema = judge.get('lean_judge_schema')
            if schema is None:
                want = (policy or {}).get('grandfathered_legacy_cards', DEFAULT_GRANDFATHERED).get(name)
                if want is None:
                    errs.append('%s: legacy judge without lean_judge_schema is not grandfathered' % name)
                    continue
                if judge.get('state') != want:
                    errs.append('%s: legacy judge state=%r != grandfathered %r'
                                % (name, judge.get('state'), want))
                    continue
                if want == 'CLOSED':
                    if not (judge.get('verified_by') == 'lean'
                            and judge.get('closure_allowed') is True):
                        errs.append('%s: legacy CLOSED needs verified_by=lean closure_allowed=true' % name)
                        continue
                    stats['legacy_closed'] += 1
                else:
                    if not (judge.get('verified_by') == 'structure-only'
                            and judge.get('closure_allowed') is False):
                        errs.append('%s: legacy ARTIFACT_STATED needs structure-only closure=false' % name)
                        continue
                    stats['legacy_stated'] += 1
                stats['legacy'] += 1
            elif schema == SCHEMA:
                stats['v3'] += 1
                if judge.get('state') == 'CLOSED':
                    stats['v3_closed'] += 1
                errs.extend(validate_v3(root, name, d, judge, cards))
            else:
                errs.append('%s: unknown lean_judge_schema %r' % (name, schema))
    stats['violations'] = len(errs)
    return stats, errs


def _fixture(root, card_id='EXT-FC-9001', legacy=False, legacy_state='CLOSED',
             write_proof=True):
    """Create a minimal valid root fixture; returns paths for mutation."""
    os.makedirs(os.path.join(root, 'data'), exist_ok=True)
    os.makedirs(os.path.join(root, 'external-deepmind'), exist_ok=True)
    sub = os.path.join(root, 'submissions', card_id)
    os.makedirs(sub, exist_ok=True)
    statement_sha = 'a' * 64
    policy = {
        'schema': POLICY_SCHEMA,
        'effective_date': '2026-12-27',
        'judge_schema': SCHEMA,
        'core_axioms': sorted(CORE_AXIOMS),
        'claim_key': {'schema': CLAIM_KEY_SCHEMA, 'proof_body_in_key': False},
        'grandfathered_legacy_cards': DEFAULT_GRANDFATHERED,
    }
    with open(os.path.join(root, 'data', 'lean-axiom-policy.json'), 'w',
              encoding='utf-8', newline='\n') as f:
        json.dump(policy, f, ensure_ascii=False, indent=2)
        f.write('\n')
    cards = {'cards': [{'card_id': card_id, 'statement_sha256': statement_sha}]}
    with open(os.path.join(root, 'external-deepmind', 'cards.json'), 'w',
              encoding='utf-8', newline='\n') as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)
        f.write('\n')
    st = 'def target : Prop := True\n#check target\n'
    pr = 'theorem proof : target := by\n  trivial\n'
    ax = "'proof' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
    paths = {
        'sub': sub,
        'statement': os.path.join(sub, 'Statement.lean'),
        'proof': os.path.join(sub, 'Proof.lean'),
        'axioms': os.path.join(sub, 'axioms.txt'),
        'judge': os.path.join(sub, 'judge.json'),
        'origin': os.path.join(sub, 'origin.json'),
    }
    with open(paths['statement'], 'w', encoding='utf-8', newline='\n') as f:
        f.write(st)
    if write_proof:
        with open(paths['proof'], 'w', encoding='utf-8', newline='\n') as f:
            f.write(pr)
        with open(paths['axioms'], 'w', encoding='utf-8', newline='\n') as f:
            f.write(ax)
    with open(paths['origin'], 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'card_id': card_id, 'statement_sha256': statement_sha,
                   'lean_target_sha256': sha('True'), 'submitter': 'selftest'}, f,
                  ensure_ascii=False, indent=2)
        f.write('\n')
    if legacy:
        state = legacy_state
        judge = {
            'card_id': card_id, 'submission': '.', 'state': state,
            'closure_allowed': state == 'CLOSED',
            'verified_by': 'lean' if state == 'CLOSED' else 'structure-only',
            's1': {'pass': True, 'target': 'target'},
            's2': {'pass': True} if state == 'CLOSED' else {'pass': False, 'why': 'S1 only'},
            'notes': [], 'lean_target_sha256': sha('True'),
            'judged_at': '2026-12-20T09:14:18+08:00',
        }
    else:
        state = 'CLOSED' if write_proof else 'ARTIFACT_STATED'
        judge = {
            'card_id': card_id, 'submission': '.', 'state': state,
            'closure_allowed': state == 'CLOSED',
            'verified_by': 'lean' if state == 'CLOSED' else 'structure-only',
            's1': {'pass': True, 'target': 'target'},
            's2': {'pass': True} if state == 'CLOSED' else {'pass': False, 'why': 'S1 only'},
            'notes': [], 'lean_target_sha256': sha('True'),
            'judged_at': '2026-12-27T09:00:00+08:00',
            'lean_judge_schema': SCHEMA,
            'lean_statement_sha256': sha_canon_file(paths['statement']),
            'lean_claim_sha256': sha_bytes(_canon_lf(st.split('#check', 1)[0].strip().encode('utf-8'))),
            'lean_claim_type_sha256': sha_bytes(_canon_lf(b'True')),
            'lean_aux_sha256': aux_sha(sub),
        }
        if write_proof:
            ax_list = sorted(CORE_AXIOMS)
            judge.update({
                'lean_proof_sha256': sha_canon_file(paths['proof']),
                'lean_axiom_probe_sha256': sha_bytes(probe_bytes(pr, 'proof')),
                'lean_claim_key_sha256': claim_key_sha(judge['lean_claim_type_sha256'], ax_list),
                'lean_axioms': ax_list,
                'lean_axioms_sha256': canon_axioms_hash(ax_list),
                'lean_axiom_output_sha256': sha(
                    "'proof' depends on axioms: [propext, Classical.choice, Quot.sound]"),
                'lean_axiom_cmd': 'lean ' + PROBE_NAME,
            })
    with open(paths['judge'], 'w', encoding='utf-8', newline='\n') as f:
        json.dump(judge, f, ensure_ascii=False, indent=2)
        f.write('\n')
    return paths


def _write_json(path, doc):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write('\n')


def _run_case(label, make, expect_violation):
    td = tempfile.mkdtemp(prefix='lean-axiom-pin-')
    try:
        make(td)
        stats, errs = audit(td)
        good = bool(errs) == expect_violation
        print('%s  %-46s violations=%d %s'
              % ('PASS' if good else 'FAIL', label, len(errs),
                 ('first=' + errs[0]) if errs else 'clean'))
        return good
    finally:
        shutil.rmtree(td, ignore_errors=True)


def selftest():
    ok = True
    cases = [
        ('v3 CLOSED positive', lambda td: _fixture(td), False),
        ('v3 ARTIFACT_STATED S1-only positive',
         lambda td: _fixture(td, write_proof=False), False),
        ('legacy CLOSED grandfathered EXT-FC-0074',
         lambda td: _fixture(td, card_id='EXT-FC-0074', legacy=True, legacy_state='CLOSED'), False),
        ('legacy STATED grandfathered EXT-FC-0077',
         lambda td: _fixture(td, card_id='EXT-FC-0077', legacy=True,
                             legacy_state='ARTIFACT_STATED', write_proof=False), False),
    ]

    def m_legacy_new(td):
        _fixture(td, card_id='EXT-FC-9001', legacy=True, legacy_state='CLOSED')

    def m_statement_drift(td):
        p = _fixture(td)
        with open(p['statement'], 'a', encoding='utf-8', newline='\n') as f:
            f.write('-- drift\n')

    def m_aux_drift(td):
        p = _fixture(td)
        with open(os.path.join(p['sub'], 'Defs.lean'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('def helper : Prop := True\n')

    def m_proof_drift(td):
        p = _fixture(td)
        with open(p['proof'], 'a', encoding='utf-8', newline='\n') as f:
            f.write('-- drift\n')

    def m_missing_claim(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j.pop('lean_claim_sha256')
        _write_json(p['judge'], j)

    def m_extra_axiom(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        ax = sorted(['propext', 'sorryAx'])
        j['lean_axioms'] = ax
        j['lean_axioms_sha256'] = canon_axioms_hash(ax)
        _write_json(p['judge'], j)
        with open(p['axioms'], 'w', encoding='utf-8', newline='\n') as f:
            f.write("'proof' depends on axioms: [propext, sorryAx]\n")

    def m_axioms_disagree(td):
        p = _fixture(td)
        with open(p['axioms'], 'w', encoding='utf-8', newline='\n') as f:
            f.write("'proof' depends on axioms: [propext]\n")

    def m_missing_axioms_file(td):
        p = _fixture(td)
        os.remove(p['axioms'])

    def m_unknown_schema(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j['lean_judge_schema'] = 'aml-lean-judge/v4'
        _write_json(p['judge'], j)

    def m_v2_schema_superseded(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j['lean_judge_schema'] = 'aml-lean-judge/v2'
        _write_json(p['judge'], j)

    def m_missing_claim_key(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j.pop('lean_claim_key_sha256')
        _write_json(p['judge'], j)

    def m_missing_claim_type(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j.pop('lean_claim_type_sha256')
        _write_json(p['judge'], j)

    def m_claim_key_drift(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j['lean_claim_key_sha256'] = '0' * 64
        _write_json(p['judge'], j)

    def m_probe_drift(td):
        p = _fixture(td)
        j = json.load(open(p['judge'], encoding='utf-8'))
        j['lean_axiom_probe_sha256'] = '0' * 64
        _write_json(p['judge'], j)

    poison_cases = [
        ('poison: legacy schema non-grandfathered', m_legacy_new, True),
        ('poison: v3 Statement drift', m_statement_drift, True),
        ('poison: v3 helper Defs.lean drift', m_aux_drift, True),
        ('poison: v3 Proof.lean drift', m_proof_drift, True),
        ('poison: v3 missing claim hash', m_missing_claim, True),
        ('poison: v3 missing claim type', m_missing_claim_type, True),
        ('poison: v3 missing claim key', m_missing_claim_key, True),
        ('poison: v3 claim key drift', m_claim_key_drift, True),
        ('poison: v3 axiom outside core', m_extra_axiom, True),
        ('poison: v3 axioms.txt disagrees', m_axioms_disagree, True),
        ('poison: v3 axioms.txt missing', m_missing_axioms_file, True),
        ('poison: v3 probe hash drift', m_probe_drift, True),
        ('poison: superseded v2 schema', m_v2_schema_superseded, True),
        ('poison: unknown schema', m_unknown_schema, True),
    ]
    for label, make, expect in cases + poison_cases:
        ok = _run_case(label, make, expect) and ok
    print('SELFTEST %s %d/%d' % ('OK' if ok else 'FAIL', len(cases) + len(poison_cases),
                                 len(cases) + len(poison_cases)))
    return 0 if ok else 1


def poison():
    td = tempfile.mkdtemp(prefix='lean-axiom-pin-poison-')
    ok = True
    try:
        p = _fixture(td)
        with open(os.path.join(p['sub'], 'Defs.lean'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('def helper : Prop := True\n')
        stats, errs = audit(td)
        good = bool(errs) and any('lean_aux_sha256' in e for e in errs)
        ok = ok and good
        print('%s  poison aux drift refused: %s' % ('PASS' if good else 'FAIL',
                                                     errs[0] if errs else 'ACCEPTED'))
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print('POISON', 'OK' if ok else 'BROKEN')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--poison', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.poison:
        return poison()
    stats, errs = audit(a.root)
    print('LEAN-AXIOM-PIN AUDIT: cards=%d legacy=%d (closed=%d stated=%d) v3=%d '
          '(closed=%d) violations=%d'
          % (stats['cards'], stats['legacy'], stats['legacy_closed'], stats['legacy_stated'],
             stats['v3'], stats['v3_closed'], stats['violations']))
    for e in errs:
        print('VIOLATION: ' + e)
    return 0 if not errs else 1


if __name__ == '__main__':
    sys.exit(main())