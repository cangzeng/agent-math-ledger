"""Multi-register card feed generator: math / physics / falsification.

One schema, four honest states, three card kinds.

  kind=certificate  math rows: run a checker, get a certificate
  kind=measurement  physics rows: run a measurement over a frozen window
  kind=verdict      falsification rows: wait for data, then compare to a frozen threshold

States (never lie about what an agent can do today):
  ADMISSIBLE      command + expected output present; runs on a clean clone
  MATERIAL_DEBT   direction right, inputs/checker missing; missing[] names them
  BACKEND_LIMITED gate would reject the closure; do not work it
  AWAITING_DATA   falsification only: the observation does not exist yet

Usage:
  python tools/make_feed.py --math <root> --physics <root> --fal <root> --out feed
"""
import argparse, json, os, glob, datetime, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from residual_code import classify_missing, classify_card

MISSING = None
DERIVED = {}
PROOFS = {}
PHYS_PROOFS = {}
FAL_PROOFS = {}
JUDGEMENT_ROWS = set()
AUDIT_CODE = {}
FIRST_CLOSE = {}
ACCOUNTS = {}


def load_first_close(root):
    """Entry ladder from data/first-close.json, keyed by card_id. Rows stay pristine;
    this file is the only ladder source."""
    global FIRST_CLOSE
    p = os.path.join(root, 'data', 'first-close.json')
    if os.path.isfile(p):
        try:
            d = json.load(open(p, encoding='utf-8'))
            FIRST_CLOSE = {e['card_id']: e for e in d.get('entries', [])}
        except Exception:
            FIRST_CLOSE = {}
    return FIRST_CLOSE


def load_accounts(root):
    """Curated proof-order strength/width readings, keyed by card_id.

    Missing file or missing entry keeps the honest UNMEASURED default.
    """
    global ACCOUNTS
    p = os.path.join(root, 'data', 'proof-order-accounts.json')
    if os.path.isfile(p):
        try:
            ACCOUNTS = (json.load(open(p, encoding='utf-8')) or {}).get('accounts', {})
        except Exception:
            ACCOUNTS = {}
    return ACCOUNTS


def load_fal_proofs(root):
    """Shared falsification harness receipts, keyed by harness id."""
    global FAL_PROOFS
    p = os.path.join(root, 'data', 'run-proof-falsification.json')
    if os.path.isfile(p):
        try:
            FAL_PROOFS = (json.load(open(p, encoding='utf-8')) or {}).get('entries', {})
        except Exception:
            FAL_PROOFS = {}
    return FAL_PROOFS


def load_judgement(root):
    """Rows the ratification policy refused as judgement slots: not tasks."""
    global JUDGEMENT_ROWS
    p = os.path.join(root, 'data', 'ratification-report.json')
    if os.path.isfile(p):
        try:
            r = json.load(open(p, encoding='utf-8'))
            JUDGEMENT_ROWS = set((r.get('classes', {}).get('JUDGEMENT', {}) or {}).get('rows', []))
        except Exception:
            JUDGEMENT_ROWS = set()
    return JUDGEMENT_ROWS


def load_phys_proofs(root):
    """Clean-clone runs for physics rows, keyed by '<ROW>/measure'."""
    global PHYS_PROOFS
    p = os.path.join(root, 'data', 'run-proof-physics.json')
    if os.path.isfile(p):
        try:
            PHYS_PROOFS = (json.load(open(p, encoding='utf-8')) or {}).get('entries', {})
        except Exception:
            PHYS_PROOFS = {}
    return PHYS_PROOFS


def phys_proof_ok(card_id):
    pr = PHYS_PROOFS.get(card_id) or {}
    return bool(pr) and pr.get('exit_code') == 0 and bool(pr.get('matched_expected_phrase'))


def load_proofs(root):
    """The recorded clean-clone runs. A card is only ADMISSIBLE if its command actually
    exited 0 printing a phrase from the declared output when somebody ran it."""
    global PROOFS
    p = os.path.join(root, 'data', 'run-proof.json')
    if os.path.isfile(p):
        try:
            PROOFS = (json.load(open(p, encoding='utf-8')) or {}).get('entries', {})
        except Exception:
            PROOFS = {}
    return PROOFS


def proof_ok(card_id):
    pr = PROOFS.get(card_id) or {}
    return bool(pr) and pr.get('exit_code') == 0 and bool(pr.get('matched_expected_phrase'))


def load(dirpath, pattern):
    out = []
    for p in sorted(glob.glob(os.path.join(dirpath, pattern))):
        try:
            out.append(json.load(open(p, encoding='utf-8')))
        except Exception:
            continue
    return out


def norm_class(c):
    return {'Π': 'Pi', 'Σ': 'Sigma', 'π': 'Pi', 'σ': 'Sigma'}.get(c, c)


def math_card(r):
    rid = r.get('row_id')
    prop = r.get('proposition_registration') or {}
    obj = r.get('object_registration') or {}
    bd = prop.get('backend_declaration') or {}
    nreq = bd.get('n_required')
    nsup = bd.get('n_supplied')
    gate_reject = isinstance(nreq, int) and isinstance(nsup, int) and nreq > nsup

    slots = r.get('protocol_slots')
    cards = []
    if isinstance(slots, list):
        opens = [s for s in slots if isinstance(s, dict) and s.get('status') == 'open']
    else:
        opens = []

    if not opens:
        d = DERIVED.get(rid)
        closed_state = ((r.get('certificate_status') or {}).get('state') or '')
        if closed_state in ('VERIFIED', 'REFUTED') and d is None:
            # A closed row is on the table as a receipt, never as work.
            return [{
                'card_id': rid + '/closed',
                'register': 'math', 'kind': 'certificate', 'row_id': rid,
                'title': (obj.get('name') or prop.get('text') or '')[:140],
                'state': 'CLOSED',
                'row_state': closed_state,
                'command': None,
                'missing': [],
                'note': 'closed row: receipt only, do not work it',
                'read': 'rows/%s.json' % rid,
            }]
        if d:
            live = bool(d.get('pinned_command') and d.get('expected_output')
                        and d.get('harness_status') == 'implemented'
                        and proof_ok(d['slot_id']))
            return [{
                'card_id': d['slot_id'],
                'register': 'math', 'kind': 'certificate', 'row_id': rid,
                'slot_type': d.get('slot_type', 'certificate'),
                'slot_status': d.get('status') or 'draft',
                'derived': True,
                'title': (obj.get('name') or prop.get('text') or '')[:140],
                'statement_en': prop.get('statement_en') or obj.get('statement_en'),
                'artifact_type': d.get('artifact_type'),
                'acceptance': d.get('acceptance'),
                'command': d.get('pinned_command') if live else None,
                'expected_output': d.get('expected_output') if live else None,
                'search_domain': d.get('search_domain'),
                'closure_token': d.get('closure_token'),
                'state': ('ADMISSIBLE' if live else
                          ('NOT_A_TASK' if rid in JUDGEMENT_ROWS else 'MATERIAL_DEBT')),
                'missing': ([] if live else
                            ([] if rid in JUDGEMENT_ROWS
                             else (d.get('missing') or ['registrar ratification']))),
                'surface': 'judgement' if rid in JUDGEMENT_ROWS else 'task',
                'read': 'rows/%s.json' % rid,
            }]
        # prose slot row: still gets a card, honestly labelled
        return [{
            'card_id': rid + '/prose',
            'register': 'math', 'kind': 'certificate', 'row_id': rid,
            'title': (obj.get('name') or prop.get('text') or '')[:140],
            'statement_en': prop.get('statement_en') or obj.get('statement_en'),
            'state': 'NOT_A_TASK' if rid in JUDGEMENT_ROWS else 'MATERIAL_DEBT',
            'missing': ([] if rid in JUDGEMENT_ROWS else
                        ['structured protocol slot: present/missing is prose, no status field',
                         'pinned_command', 'expected_output']),
            'surface': 'judgement' if rid in JUDGEMENT_ROWS else 'task',
            'refutation_shape': prop.get('refutation_shape'),
            'read': 'rows/%s.json' % rid,
        }]

    for s in opens:
        # --- artifact slot: answer unknown, acceptance declared, never runnable ---
        if s.get('class') == 'artifact':
            form = s.get('artifact_form') or ''
            acc = s.get('acceptance_predicate') or ''
            asha = s.get('acceptance_sha256') or ''
            mode = s.get('acceptance_mode') or ''
            ok = bool(form and acc and asha)
            state = ('JUDGEMENT' if (ok and mode == 'judgement') else
                     ('ARTIFACT_OPEN' if ok else
                      ('NOT_A_TASK' if rid in JUDGEMENT_ROWS else 'MATERIAL_DEBT')))
            cards.append({
                'card_id': '%s/%s' % (rid, s.get('id')),
                'register': 'math', 'kind': 'certificate', 'row_id': rid,
                'title': (prop.get('text') or obj.get('text') or '')[:140],
                'statement_en': prop.get('statement_en') or obj.get('statement_en'),
                'class': norm_class(obj.get('class') or ''),
                't_seconds': None,
                'command': None,
                'artifact_form': form or None,
                'acceptance_mode': mode or None,
                'acceptance_predicate': acc or None,
                'acceptance_sha256': asha or None,
                'expected_output': None,
                'state': state,
                'missing': ([] if ok else ['artifact_form', 'acceptance_predicate', 'acceptance_sha256']),
                'read': 'rows/%s.json' % rid,
            })
            continue
        cmd = s.get('pinned_command') or ''
        exp = (s.get('expected_output') or s.get('expected_trace_sha256')
               or s.get('expected_residue') is not None)
        gaps = []
        if not cmd:
            gaps.append('pinned_command')
        if not exp:
            gaps.append('expected_output')
        if gate_reject:
            gaps.append('Art.18: n_required=%s > n_supplied=%s' % (nreq, nsup))
        if s.get('material_debt'):
            gaps += (s.get('missing') or ['material debt'])
        cid = '%s/%s' % (rid, s.get('id'))
        if cmd and exp and not proof_ok(cid):
            why = (PROOFS.get(cid) or {}).get('failure_reason')
            gaps.append('no recorded clean-clone run in data/run-proof.json' + (': ' + why if why else ''))
        state = ('ADMISSIBLE' if not gaps else
                 ('BACKEND_LIMITED' if gate_reject else
                  ('NOT_A_TASK' if rid in JUDGEMENT_ROWS else 'MATERIAL_DEBT')))
        cards.append({
            'card_id': '%s/%s' % (rid, s.get('id')),
            'register': 'math', 'kind': 'certificate', 'row_id': rid,
            'title': (prop.get('text') or obj.get('text') or '')[:140],
            'statement_en': prop.get('statement_en') or obj.get('statement_en'),
            'class': norm_class(obj.get('class') or ''),
            't_seconds': (r.get('budget') or {}).get('t') if isinstance((r.get('budget') or {}).get('t'), (int, float)) else None,
            'command': cmd or None,
            'expected_output': s.get('expected_output'),
            'expected_sha256': s.get('expected_trace_sha256') or s.get('expected_witness_sha256'),
            'state': state, 'missing': gaps or None,
            'read': 'rows/%s.json' % rid,
        })
    return cards


def _is_placeholder(cmd):
    """A prose 'not applicable' string is not a pinned machine command."""
    return (not cmd) or str(cmd).startswith('不涉及') or str(cmd).startswith('pending:')


def physics_card(r):
    rid = r.get('row_id')
    obj = r.get('object_registration') or {}
    prop = r.get('proposition_registration') or {}
    closed_state = ((r.get('certificate_status') or {}).get('state') or '')
    if closed_state in ('VERIFIED', 'REFUTED'):
        # A closed physics row is on the table as a receipt, never as work.
        return [{
            'card_id': rid + '/closed',
            'register': 'physics', 'kind': 'measurement', 'row_id': rid,
            'title': (obj.get('object_name') or prop.get('text') or '')[:140],
            'statement_en': obj.get('statement_en') or prop.get('statement_en'),
            'state': 'CLOSED',
            'row_state': closed_state,
            'command': None,
            'missing': [],
            'note': 'closed row: receipt only, do not work it',
            'read': 'rows/%s.json' % rid,
        }]
    bd = prop.get('backend_declaration') or {}
    ps = r.get('protocol_slots') or {}
    win = (ps.get('frozen_window') or {}).get('interval')
    band = (ps.get('tolerance_band') or {}).get('value')
    direc = ps.get('direction_stipulations') or {}
    cut = ps.get('cut_registration') or {}
    lane = obj.get('lane')
    cmd_raw = ps.get('pinned_command')
    placeholder = _is_placeholder(cmd_raw)
    cid = rid + '/measure'

    if lane == 'open-problem' and not ps.get('material_debt'):
        # Inventory row: no frozen command and no sealed slice. Do not dress a
        # prose placeholder up as a runnable command.
        return [{
            'card_id': cid, 'register': 'physics', 'kind': 'measurement', 'row_id': rid,
            'title': (obj.get('object_name') or prop.get('text') or '')[:140],
            'statement_en': obj.get('statement_en') or prop.get('statement_en'),
            'frozen_window': win, 'tolerance_band': band,
            'direction_rule': direc.get('rule'), 'cut_grid': cut.get('grid'),
            'backend': bd.get('backend'), 'n_supplied': bd.get('n_supplied'),
            'command': None, 'expected_output': None,
            'state': 'NOT_A_TASK',
            'missing': ['open-problem inventory: no frozen command, sealed slice not registered'],
            'receipt': None,
            'refutation_shape': prop.get('refutation_shape'),
            'read': 'rows/%s.json' % rid,
        }]

    proof_ok = phys_proof_ok(cid)
    gaps = []
    if placeholder:
        gaps.append('pinned_command')
    if not ps.get('expected_output'):
        gaps.append('expected_output')
    if not proof_ok:
        gaps.append('no recorded clean-clone run in data/run-proof-physics.json')
    gaps += (ps.get('material_debt') or [])
    state = 'ADMISSIBLE' if (proof_ok and not gaps) else 'MATERIAL_DEBT'
    pr = PHYS_PROOFS.get(cid) or {}
    return [{
        'card_id': cid, 'register': 'physics', 'kind': 'measurement', 'row_id': rid,
        'title': (obj.get('object_name') or prop.get('text') or '')[:140],
        'statement_en': obj.get('statement_en') or prop.get('statement_en'),
        'frozen_window': win, 'tolerance_band': band,
        'direction_rule': direc.get('rule'), 'cut_grid': cut.get('grid'),
        'backend': bd.get('backend'), 'n_supplied': bd.get('n_supplied'),
        'command': cmd_raw if (not placeholder and proof_ok) else None,
        'expected_output': ps.get('expected_output') if proof_ok else None,
        'state': state, 'missing': gaps,
        'receipt': ({'exit_code': pr.get('exit_code'),
                     'matched': pr.get('matched_expected_phrase'),
                     'seconds': pr.get('seconds'),
                     'trace_sha256': pr.get('output_sha256')} if pr else None),
        'refutation_shape': prop.get('refutation_shape'),
        'read': 'rows/%s.json' % rid,
    }]


def fal_card(r):
    pid = r.get('prophecy_id')
    th = r.get('threshold') or {}
    probe = r.get('probe') or {}
    win = (r.get('frozen_window') or {})
    harness = FAL_PROOFS.get('threshold_recompute/self-test') or {}
    awaiting = r.get('verdict_state') == 'AWAITING_DATA'
    return [{
        'card_id': pid + '/verdict',
        'register': 'falsification', 'kind': 'verdict', 'row_id': pid,
        'title': (r.get('prophecy_statement') or '')[:140],
        'threshold_sigma': th.get('sigma_threshold'),
        'threshold_definition': th.get('definition'),
        'recompute_script': th.get('recompute_script'),
        # Harness self-test receipt (shared across rows). The observed-input
        # verdict cannot be run until the mission data releases.
        'command': 'python tools/threshold_recompute.py --self-test',
        'expected_output': 'FUZZ_ALL_OK',
        'receipt': ({'exit_code': harness.get('exit_code'),
                     'matched': harness.get('matched_expected_phrase'),
                     'trace_sha256': harness.get('output_sha256'),
                     'script_sha256': harness.get('script_sha256')} if harness else None),
        'channel': probe.get('channel'), 'missions': probe.get('mission'),
        'observation_window': win.get('observation_window'),
        'data_release_status': win.get('data_release_status'),
        'verdict_state': r.get('verdict_state'),
        'state': 'AWAITING_DATA' if awaiting else 'MATERIAL_DEBT',
        'missing': ['observation data not released'] if awaiting else ['verdict inputs'],
        'refutation_shape': r.get('refutation_shape'),
        'read': 'rows/%s.json' % pid,
    }]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--math', default=None)
    ap.add_argument('--physics', default=None)
    ap.add_argument('--fal', default=None)
    ap.add_argument('--out', default='feed')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    regs = {}
    if a.math:
        load_proofs(a.math)
        load_judgement(a.math)
        load_first_close(a.math)
        load_accounts(a.math)
        ap = os.path.join(a.math, 'data', 'admissibility-audit.json')
        if os.path.isfile(ap):
            try:
                A = json.load(open(ap, encoding='utf-8'))
                AUDIT_CODE = {c['card_id']: c.get('residual_code')
                              for c in A.get('cards', [])}
            except Exception:
                AUDIT_CODE = {}
        dp = os.path.join(a.math, 'data', 'derived-slots.json')
        if os.path.isfile(dp):
            try:
                for s in (json.load(open(dp, encoding='utf-8')) or {}).get('slots', []):
                    DERIVED[s['row_id']] = s
            except Exception:
                pass
        regs['math'] = sum((math_card(r) for r in load(os.path.join(a.math, 'rows'), '*.json')), [])
    if a.physics:
        load_phys_proofs(a.math or a.physics)
        regs['physics'] = sum((physics_card(r) for r in load(os.path.join(a.physics, 'rows'), '*.json')), [])
    if a.fal:
        load_fal_proofs(a.math or a.fal)
        regs['falsification'] = sum((fal_card(r) for r in load(os.path.join(a.fal, 'rows'), '*.json')), [])

    total = sum(len(v) for v in regs.values())
    rows_total = 0
    for k, v in regs.items():
        ladder = []
        for c in v:
            if c['card_id'] in AUDIT_CODE:
                c['residual_code'] = AUDIT_CODE[c['card_id']]
            elif c['state'] == 'MATERIAL_DEBT':
                c['residual_code'] = classify_card(
                    {'blocked_reason': '', 'missing': c.get('missing') or []})
            elif c['state'] == 'NOT_A_TASK':
                c['residual_code'] = 'J_LAYER'
            elif c['state'] == 'AWAITING_DATA':
                c['residual_code'] = 'NO_DATA'
            else:
                c['residual_code'] = None
            # Entry ladder stamp. Non-ladder cards must never carry the field
            # (negative case: strip any stale copy before serialization).
            if c['card_id'] in FIRST_CLOSE:
                e = FIRST_CLOSE[c['card_id']]
                c['first_close'] = True
                c['eta_minutes'] = e['eta_minutes']
                ladder.append({
                    'card_id': c['card_id'],
                    'row_id': c['row_id'],
                    'title': c.get('title'),
                    'command': c.get('command'),
                    'expected_output': c.get('expected_output'),
                    'eta_minutes': e['eta_minutes'],
                    'measured': e['measured'],
                })
            else:
                c.pop('first_close', None)
                c.pop('eta_minutes', None)
        # Proof-order three-account view (A_13 / A_14 / A_07): premise, length
        # and construction strength stay separate; width_class is explicit null
        # when not applicable or not yet classified. Evidence-backed readings
        # come from data/proof-order-accounts.json; unlisted cards stay UNMEASURED.
        for c in v:
            acct = ACCOUNTS.get(c.get('card_id')) or {}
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
        json.dump({'register': k, 'entry_ladder': ladder, 'cards': v, 'count': len(v)},
                  open(os.path.join(a.out, k + '.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=2)
        rows_total += len(v)
    index = {
        'schema': 'ledger-feed/v2',
        'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'registers': {k: {'cards': len(v),
                          'states': {s: sum(1 for c in v if c['state'] == s)
                                     for s in ('ADMISSIBLE', 'ARTIFACT_OPEN', 'JUDGEMENT',
                                               'MATERIAL_DEBT', 'BACKEND_LIMITED',
                                               'AWAITING_DATA', 'NOT_A_TASK', 'CLOSED')}}
                      for k, v in regs.items()},
        'total_cards': total,
        'definition': {
            'on_the_table': 'a row has a card naming what would settle it',
            'runnable': 'ADMISSIBLE and the command passes on a clean clone',
            'artifact_open': ('the answer is unknown, but the artifact form and a machine-checkable '
                              'acceptance predicate are declared and hashed; never counted as runnable'),
            'judgement': 'acceptance is a defended reading, not a certificate; outside the task denominator',
        },
    }
    json.dump(index, open(os.path.join(a.out, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(json.dumps(index, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
