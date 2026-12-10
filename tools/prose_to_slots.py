"""Transcribe prose-only rows into structured (draft) protocol slots.

A row is prose-only when it carries no protocol_slots at all. Such a row states, in
`proposition_registration.refutation_shape`, what a refutation would have to look like —
but there is no machine-readable slot to file a certificate under. This tool derives one.

Honesty rules:
  * the slot is `status: "draft"` and `ratification.required: true`; a closure filed
    against it does not count until a registrar ratifies the slot
  * `acceptance` is the source `refutation_shape` verbatim, never paraphrased
  * `pinned_command` and `expected_output` are null: this tool cannot invent them
  * rows whose slots exist (open or closed) are never touched

Output is derived-only: data/derived-slots.json. Row files are not modified.

Usage: python3 tools/prose_to_slots.py [repo-root]
"""
import glob, json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
ROWS = os.path.join(ROOT, 'rows')
OUT = os.path.join(ROOT, 'data', 'derived-slots.json')

ARTIFACT_RULES = [
    ('certificate', re.compile(r'checker|check|compute|exhaustive|recompute|hash|digest', re.I)),
    ('counterexample', re.compile(r'counterexample|反例|构造|witness|见证', re.I)),
    ('proof', re.compile(r'proof|证明|induction|引理|lemma', re.I)),
    ('measurement', re.compile(r'measure|测量|data|数据|观测', re.I)),
    ('refutation', re.compile(r'refut|反驳|否定', re.I)),
]


def has_any_slot(row):
    """A row has a slot only if the slot is machine-checkable.

    A prose dict of the shape {"present": [strings], "missing": [strings]} is NOT a slot:
    it is a prose assessment. Those rows are exactly the ones this tool transcribes.
    """
    ps = row.get('protocol_slots')
    if isinstance(ps, list):
        return any(isinstance(s, dict) and (s.get('id') or s.get('pinned_command')) for s in ps)
    if isinstance(ps, dict):
        if any(isinstance(v, dict) for v in ps.values()):
            return True
        if any(k in ps for k in ('frozen_window', 'tolerance_band', 'direction_stipulations',
                                 'cut_registration', 'pinned_command')):
            return True
        return False
    return False


def prose_assessment(row):
    ps = row.get('protocol_slots')
    if not isinstance(ps, dict):
        return [], []
    present = [x for x in (ps.get('present') or []) if isinstance(x, str)]
    missing = [x for x in (ps.get('missing') or []) if isinstance(x, str)]
    return present, missing


def artifact_type(text):
    for name, rx in ARTIFACT_RULES:
        if rx.search(text or ''):
            return name
    return 'unspecified'


def first_clause(text):
    t = (text or '').strip()
    for sep in (';', '。', '\n'):
        if sep in t:
            return t.split(sep)[0].strip()
    return t


slots, skipped = [], 0
for path in sorted(glob.glob(os.path.join(ROWS, '*.json'))):
    row = json.load(open(path, encoding='utf-8'))
    rid = row.get('row_id')
    if has_any_slot(row):
        skipped += 1
        continue
    prop = row.get('proposition_registration') or {}
    shape = prop.get('refutation_shape')
    state = (row.get('certificate_status') or {}).get('state')
    present, declared_missing = prose_assessment(row)
    missing = ['registrar ratification of the transcribed slot',
               'pinned_command', 'expected_output']
    if not shape:
        missing.append('refutation_shape absent from the row: nothing was transcribed')
    slots.append({
        'slot_id': '%s/DERIVED-01' % rid,
        'row_id': rid,
        'status': 'draft',
        'derived': True,
        'derivation': {
            'method': 'transcribed_from_refutation_shape',
            'source_field': 'proposition_registration.refutation_shape',
            'ratified': False,
            'ratification': 'a registrar must promote status draft -> open before any closure counts',
        },
        'settles': first_clause(shape),
        'acceptance': shape,
        'artifact_type': artifact_type(shape),
        'pinned_command': None,
        'expected_output': None,
        'row_state': state,
        'effort_minutes': {'min': 20, 'max': 30,
                           'basis': 'rule of thumb for reading the row and writing one certificate; '
                                    'not measured on this register'},
        'row_declared_present': present,
        'row_declared_missing': declared_missing,
        'missing': missing,
        'read': 'rows/%s.json' % rid,
    })

os.makedirs(os.path.dirname(OUT), exist_ok=True)
payload = {
    'schema': 'derived-slots/v1',
    'derived_only': True,
    'note': ('One draft slot per prose-only row. Transcribed, not ratified: a closure filed '
             'against a draft slot does not count until a registrar promotes it to open. '
             'No command or expected output is invented here.'),
    'source': 'https://github.com/cangzeng/agent-math-ledger/tree/main/rows',
    'counts': {'rows_scanned': len(slots) + skipped, 'rows_with_slots_untouched': skipped,
               'draft_slots': len(slots),
               'with_refutation_shape': sum(1 for s in slots if s['acceptance'])},
    'slots': slots,
}
json.dump(payload, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
print('WROTE', OUT)
print(json.dumps(payload['counts'], ensure_ascii=False))
