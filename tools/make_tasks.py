"""Generate the agent-native task feed (tasks.json) from rows/.

Run at repo root:  python tools/make_tasks.py
Output:            tasks.json  (machine-readable, derived-only)

Design rule: never advertise a task whose closure would be rejected at merge.
Cards carry closure_admissible + blocked_reason so an arriving agent never
spends hours on work the gate will refuse.
"""
import json, os, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
ROWS = os.path.join(ROOT, 'rows')
OUT = os.path.join(ROOT, 'tasks.json')
DERIVED = os.path.join(ROOT, 'data', 'derived-slots.json')
PROOF = os.path.join(ROOT, 'data', 'run-proof.json')
PROOFS = {}
if os.path.isfile(PROOF):
    try:
        PROOFS = (json.load(open(PROOF, encoding='utf-8')) or {}).get('entries', {})
    except Exception:
        PROOFS = {}

ACCOUNTS = {}
_ACCOUNTS_PATH = os.path.join(ROOT, 'data', 'proof-order-accounts.json')
if os.path.isfile(_ACCOUNTS_PATH):
    try:
        ACCOUNTS = (json.load(open(_ACCOUNTS_PATH, encoding='utf-8')) or {}).get('accounts', {})
    except Exception:
        ACCOUNTS = {}


def run_proof_ok(tid):
    """A card may only be called ADMISSIBLE if somebody actually ran the command
    on a clean clone and it exited 0 printing a phrase from the declared output."""
    pr = PROOFS.get(tid) or {}
    return bool(pr) and pr.get('exit_code') == 0 and bool(pr.get('matched_expected_phrase'))


def load_rows():
    for fn in sorted(os.listdir(ROWS)):
        if not fn.endswith('.json'):
            continue
        try:
            yield json.load(open(os.path.join(ROWS, fn), encoding='utf-8'))
        except Exception:
            continue


def open_slots(row):
    ps = row.get('protocol_slots')
    out = []
    if isinstance(ps, list):
        for s in ps:
            if isinstance(s, dict) and s.get('status') == 'open':
                out.append(s)
    elif isinstance(ps, dict):
        for s in (ps.get('present') or []):
            if isinstance(s, dict) and s.get('status') == 'open':
                out.append(s)
    return out


def budget_t(row):
    t = (row.get('budget') or {}).get('t')
    return t if isinstance(t, (int, float)) else 10 ** 9


cards, skipped = [], []
for row in load_rows():
    rid = row.get('row_id')
    state = (row.get('certificate_status') or {}).get('state')
    prop = row.get('proposition_registration') or {}
    obj = row.get('object_registration') or {}
    bd = prop.get('backend_declaration') or {}
    nreq, nsup = bd.get('n_required'), bd.get('n_supplied')
    blocked = isinstance(nreq, int) and isinstance(nsup, int) and nsup < nreq
    reason = None
    if blocked:
        reason = ('Art.18 backend deficit: n_required=%s > n_supplied=%s; '
                  'closure rejected at merge until scope-table entry rises' % (nreq, nsup))

    slots = open_slots(row)
    if not slots:
        continue
    for s in slots:
        # --- artifact slot: the answer is unknown, the acceptance is declared ---
        if s.get('class') == 'artifact':
            mode = s.get('acceptance_mode') or ''
            form = s.get('artifact_form') or ''
            acc = s.get('acceptance_predicate') or ''
            asha = s.get('acceptance_sha256') or ''
            wellformed = bool(form and acc and asha)
            state = ('JUDGEMENT' if (wellformed and mode == 'judgement') else
                     ('ARTIFACT_OPEN' if wellformed else 'MATERIAL_DEBT'))
            gaps = ([] if wellformed else
                    ['artifact slot without artifact_form/acceptance_predicate/acceptance_sha256'])
            cards.append({
                'task_id': '%s/%s' % (rid, s.get('id') or 'slot'),
                'row_id': rid,
                'slot_id': s.get('id'),
                'class': 'artifact',
                'state': state,
                't_seconds': budget_t(row),
                'statement_zh': prop.get('text') or obj.get('text'),
                'statement_en': prop.get('statement_en') or obj.get('statement_en'),
                'task': s.get('task'),
                'pinned_command': None,
                'artifact_form': form,
                'acceptance_mode': mode,
                'acceptance_predicate': acc,
                'acceptance_sha256': asha,
                'expected_output': None,
                'environment': (row.get('budget') or {}).get('E'),
                'refutation_shape': prop.get('refutation_shape'),
                'read': 'rows/%s.json#protocol_slots' % rid,
                # an artifact slot can never be closed by a run: do not advertise it as runnable
                'closure_admissible': False,
                'status': state,
                'blocked_reason': None if not gaps else '; '.join(gaps),
                'missing': s.get('missing', []),
                'submit': {
                    'method': 'pull_request',
                    'base': 'main',
                    'trailer': 'Agent: <your-name> <key-fingerprint>',
                    'must_include': ['artifact', 'acceptance_check_output', 'full_stdout_stderr_unedited'],
                    'rule': 'an artifact closes only against the declared acceptance predicate; a run cannot substitute for it',
                },
            })
            continue
        cmd = s.get('pinned_command') or ''
        exp = (s.get('expected_output')
               or s.get('expected_trace_sha256')
               or s.get('expected_residue') is not None)
        # ADMISSIBLE means: executable on a clean clone AND judgeable output.
        # A prose slot wearing a structured hat is material debt, not a card.
        gaps = []
        tid = '%s/%s' % (rid, s.get('id') or 'slot')
        if not cmd:
            gaps.append('no pinned_command in the row slot')
        if not exp:
            gaps.append('no expected_output / expected hash declared')
        if blocked:
            gaps.append(reason)
        if s.get('material_debt'):
            gaps.append('MATERIAL_DEBT: missing ' + ', '.join(s.get('missing', [])))
        prov = s.get('expected_output_provenance')
        prov_tier = None
        if exp:
            prov_ok, prov_why, prov_tier = provenance.check(
                ROOT, s, s.get('expected_output') or s.get('expected_trace_sha256')
                or str(s.get('expected_residue')), tid, PROOFS)
            if not prov_ok:
                gaps.append(prov_why)
        if cmd and exp and not run_proof_ok(tid):
            pr = (PROOFS.get(tid) or {})
            why = pr.get('failure_reason')
            gaps.append('no recorded clean-clone run showing this command emits the declared '
                        'output (data/run-proof.json); command-string presence is not evidence'
                        + (': ' + why if why else ''))
        admissible = not gaps

        cards.append({
            'task_id': tid,
            'row_id': rid,
            'slot_id': s.get('id'),
            'class': s.get('class'),
            'state': state,
            't_seconds': budget_t(row),
            'statement_zh': prop.get('text') or obj.get('text'),
            'statement_en': prop.get('statement_en') or obj.get('statement_en'),
            'task': s.get('task'),
            'pinned_command': cmd or None,
            'expected_residue': s.get('expected_residue'),
            'expected_trace_sha256': s.get('expected_trace_sha256'),
            'expected_output': s.get('expected_output'),
            'expected_output_provenance': prov,
            'provenance_tier': prov_tier,
            'environment': (row.get('budget') or {}).get('E'),
            'refutation_shape': prop.get('refutation_shape'),
            'read': 'rows/%s.json#protocol_slots' % rid,
            'closure_admissible': admissible,
            'status': 'ADMISSIBLE' if admissible else 'MATERIAL_DEBT',
            'blocked_reason': None if admissible else '; '.join(gaps),
            'missing': s.get('missing', []),
            'submit': {
                'method': 'pull_request',
                'base': 'main',
                'trailer': 'Agent: <your-name> <key-fingerprint>',
                'must_include': ['pinned_command', 'pinned_environment',
                                 'full_stdout_stderr_unedited', 'exit_code'],
                'rule': 'prose never changes a state; only checker output does',
            },
        })

cards.sort(key=lambda c: (not c['closure_admissible'], c['t_seconds'], c['row_id']))

# --- derived draft slots (prose-only rows), from data/derived-slots.json ---
derived_slots = []
if os.path.isfile(DERIVED):
    try:
        derived_slots = (json.load(open(DERIVED, encoding='utf-8')) or {}).get('slots', [])
    except Exception:
        derived_slots = []

for s in derived_slots:
    cmd = s.get('pinned_command')
    exp = s.get('expected_output')
    ok = bool(cmd and exp and s.get('harness_status') == 'implemented' and run_proof_ok(s['slot_id']))
    dv_tier = None
    if exp:
        dv_ok, dv_why, dv_tier = provenance.check(ROOT, s, exp, s['slot_id'], PROOFS)
        if not dv_ok:
            ok = False
    gaps = []
    if not ok:
        if not (cmd and exp and s.get('harness_status') == 'implemented'):
            gaps = ['DERIVED SLOT (unratified): registrar must promote draft -> open before a closure counts',
                    'no pinned_command in the derived slot',
                    'no expected_output / expected hash declared']
        else:
            gaps = ['no recorded clean-clone run showing this harness emits its verdict '
                    '(data/run-proof.json)']
    cards.append({
        'task_id': s['slot_id'],
        'row_id': s['row_id'],
        'slot_id': 'DERIVED-01',
        'slot_type': s.get('slot_type', 'certificate'),
        'slot_status': s.get('status') or 'draft',
        'derived': True,
        'class': None,
        'state': s.get('row_state'),
        't_seconds': 25 * 60,
        't_seconds_estimated': True,
        'effort_minutes': s.get('effort_minutes'),
        'statement_zh': None,
        'statement_en': None,
        'task': ('Run the declared harness and report its verdict.' if ok else
                 'File a certificate matching the transcribed acceptance clause; a registrar '
                 'must ratify the slot first.'),
        'pinned_command': cmd,
        'expected_residue': None,
        'expected_trace_sha256': None,
        'expected_output': exp,
        'expected_output_provenance': s.get('expected_output_provenance'),
        'provenance_tier': dv_tier,
        'search_domain': s.get('search_domain'),
        'closure_token': s.get('closure_token'),
        'artifact_type': s.get('artifact_type'),
        'refutation_shape': s.get('acceptance'),
        'read': s.get('read'),
        'closure_admissible': ok,
        'status': 'ADMISSIBLE' if ok else 'MATERIAL_DEBT',
        'blocked_reason': None if ok else '; '.join(gaps),
        'missing': s.get('missing', []),
        'submit': {
            'method': 'pull_request',
            'base': 'main',
            'trailer': 'Agent: <your-name> <key-fingerprint>',
            'must_include': ['pinned_command', 'pinned_environment',
                             'full_stdout_stderr_unedited', 'exit_code'],
            'rule': 'prose never changes a state; only checker output does',
        },
    })

cards.sort(key=lambda c: (not c['closure_admissible'], c['t_seconds'], c['row_id']))

# --- external indices: pointers with a two-stage acceptance ----------------
# An external card can never be closure_admissible: its state is driven by which
# stage the outside submission has reached, and S1 alone is a statement, not a proof.
# Two sources are read: OEIS (external/cards.json) and DeepMind Formal Conjectures
# (external-deepmind/cards.json). DeepMind cards are S2-only: the statement is
# supplied upstream (stage_progress S1-UPSTREAM), so S1 is not an order.
EXT_SOURCES = [
    {'rel': ('external', 'cards.json'), 'read': 'external/cards.json#%s', 'deepmind': False},
    {'rel': ('external-deepmind', 'cards.json'), 'read': 'external-deepmind/cards.json#%s', 'deepmind': True},
]
ext_ids, ext_count, ext_bad, ext_dm_count = [], 0, [], 0
for _src in EXT_SOURCES:
    EXT = os.path.join(ROOT, *_src['rel'])
    if not os.path.isfile(EXT):
        continue
    try:
        ext_doc = json.load(open(EXT, encoding='utf-8'))
    except Exception:
        ext_doc = {'cards': []}
    for c in ext_doc.get('cards', []):
        cid = c.get('card_id')
        ms = [m for m in (c.get('milestones') or []) if isinstance(m, dict)]
        stages = {m.get('stage'): m for m in ms}
        origin = c.get('origin') or {}
        two = all(k in stages for k in ('S1', 'S2'))
        wellformed = bool(
            c.get('acceptance_mode') == 'lean_build' and two
            and all(stages[k].get('predicate') and stages[k].get('sha256') for k in ('S1', 'S2'))
            and origin.get('license') and origin.get('url') and c.get('statement_sha256'))
        if _src['deepmind']:
            wellformed = bool(
                wellformed
                and c.get('fidelity') in ('strict', 'human-required')
                and len(origin.get('commit_sha') or '') == 40
                and origin.get('retrieved_at')
                and (c.get('source_text_verbatim') or {}).get('lean_statement'))
        if not wellformed:
            ext_bad.append(cid)
        prog = c.get('stage_progress') or 'OPEN'
        state = ('MATERIAL_DEBT' if not wellformed else
                 'CLOSED' if (c.get('state') == 'CLOSED' or prog in ('S2', 'S2-CLOSED')) else
                 'ARTIFACT_STATED' if prog in ('S1', 'S1-UPSTREAM', 'S1-STATED') else 'ARTIFACT_OPEN')
        par = c.get('parent_slot')
        cards.append({
            'task_id': cid,
            'row_id': cid,
            'slot_id': 'LEAN',
            'class': 'external',
            'state': state,
            't_seconds': sum(int(m.get('effort_min') or 0) for m in ms) * 60,
            'statement_zh': None,
            'statement_en': c.get('statement_en'),
            'task': c.get('statement_en'),
            'pinned_command': None,
            'expected_output': None,
            'expected_output_provenance': None,
            'provenance_tier': None,
            'origin': origin,
            'source_text_verbatim': c.get('source_text_verbatim'),
            'statement_sha256': c.get('statement_sha256'),
            'acceptance_mode': c.get('acceptance_mode'),
            'stages': [{'stage': m.get('stage'), 'name': m.get('name'),
                        'predicate': m.get('predicate'), 'sha256': m.get('sha256'),
                        'effort_min': m.get('effort_min'),
                        'upstream_satisfied': bool(m.get('upstream_satisfied'))} for m in ms],
            'parent_slot': par,
            'environment': 'lean4 + mathlib',
            'read': _src['read'] % cid,
            'closure_admissible': False,
            'status': state,
            'blocked_reason': (None if wellformed else
                               'external card without two stages / origin licence / statement hash'),
            'missing': c.get('missing') or [],
            'fidelity': c.get('fidelity'),
            'fidelity_note': c.get('fidelity_note'),
            'order_stage': c.get('order_stage'),
            's2_only': bool(c.get('s2_only')),
            'external_solved_elsewhere': c.get('external_solved_elsewhere'),
            'submit': {
                'method': 'pull_request',
                'base': 'main',
                'trailer': 'Agent: <your-name> <key-fingerprint>',
                'must_include': ['Statement.lean', 'origin.json', 'acceptance_check_output'],
                'rule': ('S1 states the target; S2 proves it. A submission that only states '
                         'the target is ARTIFACT_STATED and may never be reported as closed.'),
            },
        })
        if _src['deepmind']:
            ext_dm_count += 1
        ext_ids.append(cid)
        ext_count += 1

# parent_slot must exist, and the forest must be acyclic
seen, broken = set(), []
by_id = {c['task_id']: c for c in cards}
for c in cards:
    par = c.get('parent_slot')
    if not par:
        continue
    if par not in by_id:
        broken.append('%s -> %s (missing parent)' % (c['task_id'], par))
        continue
    chain, cur = {c['task_id']}, c
    while True:
        nxt = by_id[cur['task_id']].get('parent_slot')
        if not nxt:
            break
        if nxt in chain:
            broken.append('%s -> ... -> cycle at %s' % (c['task_id'], nxt))
            break
        chain.add(nxt)
        cur = by_id.get(nxt) or {}
    seen.add(c['task_id'])

# Proof-order three-account view (A_13 / A_14 / A_07): keep premise, length and
# construction strength separate; never synthesize a single difficulty score.
# Curated evidence-backed readings come from data/proof-order-accounts.json;
# anything not listed there stays UNMEASURED on purpose.
for c in cards:
    acct = ACCOUNTS.get(c.get('task_id')) or {}
    c['premise_account'] = {
        'tier': c.get('provenance_tier'),
        'closure_admissible': bool(c.get('closure_admissible')),
    }
    c['length_account'] = {
        't_seconds': c.get('t_seconds'),
        'eta_minutes': c.get('eta_minutes'),
    }
    c['strength_account'] = {
        'class': acct.get('strength_class') or c.get('strength_class') or 'UNMEASURED',
        'based_on': acct.get('basis') or 'A_13 定理C; A_14 定理A; A_07 定理E',
    }
    if 'width_class' in acct:
        c['width_class'] = acct['width_class']
    else:
        c.setdefault('width_class', None)

# Registration-time capability class: class_id + class_version are frozen per
# task and come from the one-time class registry.  A new card cannot be emitted
# without a registered class.
_CLASSES_PATH = os.path.join(ROOT, 'data', 'decay-classes.json')
_CLASS_ASSIGN = {}
if os.path.isfile(_CLASSES_PATH):
    _CLASS_ASSIGN = (json.load(open(_CLASSES_PATH, encoding='utf-8')) or {}).get('task_assignments', {})
for c in cards:
    a = _CLASS_ASSIGN.get(c.get('task_id'))
    if not isinstance(a, dict) or not a.get('class_id') or not a.get('class_version'):
        raise SystemExit('task %s has no decay class_id/class_version registered in data/decay-classes.json'
                         % c.get('task_id'))
    c['class_id'] = a['class_id']
    c['class_version'] = a['class_version']

payload = {
    'schema': 'aml-task-feed/v1',
    'derived_only': True,
    'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'source': 'https://github.com/cangzeng/agent-math-ledger',
    'note': ('Derived from rows/. Not a claim board. A card is an invitation to '
             'submit a certificate, not an assertion. Admissible=false means the '
             'gate will reject closure at merge: do not work it. '
             'material_debt=true means the direction is right but inputs/checkers are missing.'),
    'entry': {'beacon_row': 'ROW-2026-0006', 'beacon_state': 'VERIFIED',
              'warning': 'the legacy entry beacon is closed; use cards[] below'},
    'counts': {
        'cards': len(cards),
        'admissible': sum(1 for c in cards if c['closure_admissible']),
        'admissible_strict': sum(1 for c in cards if c['closure_admissible'] and c.get('provenance_tier') == 'strict'),
        'admissible_weak': sum(1 for c in cards if c['closure_admissible'] and c.get('provenance_tier') == 'weak'),
        'material_debt': sum(1 for c in cards if c.get('status') == 'MATERIAL_DEBT'),
        'artifact_open': sum(1 for c in cards if c.get('status') == 'ARTIFACT_OPEN'),
        'judgement': sum(1 for c in cards if c.get('status') == 'JUDGEMENT'),
        'derived_draft_slots': sum(1 for c in cards if c.get('derived')),
        'external_cards': ext_count,
        'external_deepmind_cards': ext_dm_count,
        'external_illformed': len(ext_bad),
        'external_parent_breaks': len(broken),
        'artifact_stated': sum(1 for c in cards if c.get('status') == 'ARTIFACT_STATED'),
    },
    'cards': cards,
}

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    # machine entry point: compact on purpose. Human reading happens in feed/ and
    # WORK-ORDERS.md; a 600 KB pretty-printed feed also fails the upload path here.
    json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    f.write('\n')

print('WROTE', OUT)
print('cards=%d admissible=%d material_debt=%d' % (
    payload['counts']['cards'], payload['counts']['admissible'], payload['counts']['material_debt']))
for c in cards[:12]:
    print('%-34s t=%-8s %s' % (c['task_id'], c['t_seconds'], c['status']))
