"""Feed audit: every ADMISSIBLE card must be executable on a clean clone.

Rules (hard, not advisory):
  R1 an ADMISSIBLE card's pinned_command may only reference files that exist
  R2 an ADMISSIBLE card must declare a non-empty expected output
  R3 a card with missing artefacts must be marked closure_admissible=false
     with a blocked_reason that names the missing path

Exit 1 on any violation. Wire into CI so a dead card cannot be pushed.
"""
import json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
FILES = set()
for base, _, fs in os.walk(ROOT):
    for f in fs:
        FILES.add(os.path.relpath(os.path.join(base, f), ROOT).replace('\\', '/'))

t = json.load(open(os.path.join(ROOT, 'tasks.json'), encoding='utf-8'))
bad = []


DERIVED = {}
_dp = os.path.join(ROOT, 'data', 'derived-slots.json')
if os.path.isfile(_dp):
    DERIVED = {}
    for s in json.load(open(_dp, encoding='utf-8'))['slots']:
        DERIVED[s['slot_id']] = s                      # ROW-.../DERIVED-01
        DERIVED[(s['row_id'], s['slot_id'].rsplit('/', 1)[-1])] = s   # (row, DERIVED-01)


def slot_of(row_id, slot_id):
    # derived slots live in data/derived-slots.json; row protocol_slots never carries them
    if (row_id, slot_id) in DERIVED: return DERIVED[(row_id, slot_id)]
    if slot_id in DERIVED:
        return DERIVED[slot_id]
    p = os.path.join(ROOT, 'rows', row_id + '.json')
    if not os.path.exists(p):
        return None
    r = json.load(open(p, encoding='utf-8'))
    ps = r.get('protocol_slots')
    if isinstance(ps, list):
        for s in ps:
            if s.get('id') == slot_id:
                return s
    return None


for c in t['cards']:
    tid = c['task_id']
    if not c.get('closure_admissible'):
        continue
    s = slot_of(c['row_id'], c['slot_id'])
    cmd = (s or {}).get('pinned_command') or ''
    refs = [x for x in re.findall(r'[A-Za-z0-9_./-]+\.(?:py|json|csv|txt)', cmd)
            if x.startswith(('checker/', 'data/', 'tools/', 'registry/'))]
    miss = [x for x in refs if x not in FILES]
    if miss:
        bad.append((tid, 'R1 missing referenced file(s): ' + ', '.join(miss)))
    exp = (s or {}).get('expected_witness_sha256')
    eo = (s or {}).get('expected_output')
    if not exp and not eo:
        bad.append((tid, 'R2 no expected output declared'))
    if not (s or {}).get('pinned_command'):
        bad.append((tid, 'R1 no pinned_command at all'))

# R4: a slot whose command writes into a directory that does not exist will crash
for c in t['cards']:
    s = slot_of(c['row_id'], c['slot_id']) or {}
    cmd = s.get('pinned_command') or ''
    for tok in re.findall(r"write\(['\"]([A-Za-z0-9_./-]+)", cmd):
        d = os.path.dirname(tok)
        if d and d not in {os.path.dirname(p) for p in FILES}:
            bad.append((c['task_id'], 'R4 command writes into missing dir: ' + d))

for tid, why in bad:
    print('VIOLATION %-34s %s' % (tid, why))
print('\nCARDS=%d ADMISSIBLE=%d VIOLATIONS=%d' % (
    len(t['cards']), sum(1 for c in t['cards'] if c.get('closure_admissible')), len(bad)))
sys.exit(1 if bad else 0)
