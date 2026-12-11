"""Backfill expected_output_provenance on every slot that declares an output.

Two populations, deliberately different:

  strict (derivation)  the expected string is a concrete value that a pinned
                       script in this repo prints; sha256 of the script IS the
                       evidence. Only rows whose output is a value, not a
                       verdict template, qualify.

  weak (observed_stdout) a template or verdict string ("RESULT: ALL CHECKS
                       PASS", "RECEIPT_OK <id>"). Reproducible, but the phrase
                       is the author's. Legal, and a standing work order: replace
                       it with a concrete pinned value and cite the corpus.

Run: python tools/add_provenance.py .
"""
import glob, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'

STRICT = {                      # task_id -> (ref, why)
    'ROW-2026-0193/T1-recompute': ('checker/fibonacci_multiplicity_0193.py',
                                   'multiplicities are printed by this script; recompute from its bytes'),
    'ROW-2026-0194/T1-enumerate': ('checker/solution_families_c1_0194.py',
                                   'C1 count is enumerated by this script; recompute from its bytes'),
    'ROW-2026-0195/T1-enumerate': ('checker/window_variants_c2_0195.py',
                                   'window counts are enumerated by this script; recompute from its bytes'),
}

proofs = {}
pp = os.path.join(ROOT, 'data', 'run-proof.json')
if os.path.isfile(pp):
    proofs = (json.load(open(pp, encoding='utf-8')) or {}).get('entries', {})

rows = sorted(glob.glob(os.path.join(ROOT, 'rows', '*.json')))
touched, missing_entry = 0, []
for path in rows:
    row = json.load(open(path, encoding='utf-8'))
    rid = row.get('row_id')
    slots = row.get('protocol_slots') or []
    if isinstance(slots, dict):
        slots = slots.get('present') or []
    changed = False
    for s in slots:
        if not isinstance(s, dict):
            continue
        out = s.get('expected_output')
        if not out:
            continue
        tid = '%s/%s' % (rid, s.get('id') or 'slot')
        if tid in STRICT:
            ref, note = STRICT[tid]
            body = open(os.path.join(ROOT, ref.replace('/', os.sep)), 'rb').read()
            s['expected_output_provenance'] = {
                'source': 'derivation',
                'ref': ref,
                'sha256_output': provenance.sha256_text(out),
                'sha256_evidence': provenance.sha256_bytes(body),
                'note': note,
            }
        else:
            pr = proofs.get(tid)
            if not pr or pr.get('exit_code') != 0:
                # no successful observation exists: claiming one would be a lie
                missing_entry.append(tid)
                continue
            s['expected_output_provenance'] = {
                'source': 'observed_stdout',
                'ref': 'data/run-proof.json#%s' % tid,
                'sha256_output': provenance.sha256_text(out),
                'sha256_evidence': provenance.sha256_text(json.dumps(pr, sort_keys=True, ensure_ascii=False)),
                'note': 'reproducible only: the phrase is the author\'s wording, not an external fact. '
                        'Work order: replace with the concrete pinned value and cite the corpus.',
            }
        changed = True
    if changed:
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(row, f, ensure_ascii=False, indent=2)
            f.write('\n')
        touched += 1

print('rows touched', touched)
print('slots with expected_output but no run-proof entry (left unprovened):', len(missing_entry))
for t in missing_entry[:10]:
    print('  ', t)

# --- derived draft slots (data/derived-slots.json) ---
dp = os.path.join(ROOT, 'data', 'derived-slots.json')
if os.path.isfile(dp):
    doc = json.load(open(dp, encoding='utf-8'))
    n = 0
    for s in doc.get('slots') or []:
        out = s.get('expected_output')
        if not out:
            continue
        sid = s.get('slot_id')
        pr = proofs.get(sid)
        if not pr:
            missing_entry.append(sid)
            continue
        s['expected_output_provenance'] = {
            'source': 'observed_stdout',
            'ref': 'data/run-proof.json#%s' % sid,
            'sha256_output': provenance.sha256_text(out),
            'sha256_evidence': provenance.sha256_text(json.dumps(pr, sort_keys=True, ensure_ascii=False)),
            'note': 'reproducible only: harness verdict template. Work order: pin the concrete verdict '
                    'value the harness prints and cite it.',
        }
        n += 1
    with open(dp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('derived slots given provenance:', n)

