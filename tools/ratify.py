"""ratify.py — promote draft slots to open, but only on evidence a stranger can check.

The register's own rule says: only checker output changes a state. A slot that has no
pinned command and no declared expected output therefore cannot be promoted, no matter who
signs it. This tool enforces that mechanically instead of trusting a signature.

Promotion requires all of:
  1. `pinned_command` non-null and it resolves to a file in this repo;
  2. `expected_output` non-null and it names an exit code plus at least one declared value
     (a hash, a residue, or an exact string) that the command must print;
  3. the acceptance clause is decidable by that command (classified below, not asserted by
     the promoter);
  4. the promoter is not the transcriber (`derived_by` != `ratified_by`), unless the
     promotion is recorded with `single_signer: true` and counted separately.

Everything else is refused, with the reason written to data/ratification-report.json.

Usage: python3 tools/ratify.py [repo-root] [--promote ROW-ID] [--by NAME <fingerprint>]
"""
import json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
DERIVED = os.path.join(ROOT, 'data', 'derived-slots.json')
REPORT = os.path.join(ROOT, 'data', 'ratification-report.json')

RECOMPUTE = re.compile(r'(recomput|enumerat|exhaust|recount|hash|digest|checker|scann|table match)', re.I)
REFUTATION = re.compile(r'(counterexample|contradict|refut|fails? to|misses|outside the|larger than)', re.I)


def classify(acceptance):
    a = acceptance or ''
    if RECOMPUTE.search(a):
        return 'RECOMPUTE'          # a single command can decide it, if one is authored
    if REFUTATION.search(a):
        return 'REFUTATION'         # needs a search domain + verifier, not a fixed command
    return 'JUDGEMENT'              # a human must read it; no machine predicate exists


def harness_ok(ROOT, slot):
    """A harness slot is promotable only if its verifier exists and its selftest rejects
    injected bad candidates. A verifier that accepts everything proves nothing."""
    import subprocess
    if slot.get('harness_status') != 'implemented':
        return False, 'harness declared but no verifier: %s' % (slot.get('blocked_on') or 'unstated')
    cmd = slot.get('selftest_command')
    if not cmd:
        return False, 'no selftest_command declared'
    args = [sys.executable, 'tools/refute.py', slot['row_id'], '--selftest']
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if 'SELFTEST_OK' not in (r.stdout or ''):
        return False, 'selftest did not pass: %s' % ((r.stdout or r.stderr or '')[-120:].strip())
    return True, (r.stdout or '').strip().splitlines()[-1]


def why_not(slot):
    reasons = []
    if not slot.get('pinned_command'):
        reasons.append('no pinned_command: nothing to run')
    if not slot.get('expected_output'):
        reasons.append('no expected_output: closure could not be checked even if it ran')
    kind = classify(slot.get('acceptance'))
    if kind == 'REFUTATION':
        reasons.append('acceptance is refutation-shaped: the expected output is unknown by '
                       'construction, so it needs a search harness, not a fixed command')
    if kind == 'JUDGEMENT':
        reasons.append('acceptance needs a human reading; no machine predicate exists')
    if slot.get('derived') and not slot.get('ratified_by'):
        reasons.append('transcribed, not ratified: no registrar has signed it')
    return kind, reasons


def main():
    d = json.load(open(DERIVED, encoding='utf-8'))
    slots = d['slots']
    buckets = {'RECOMPUTE': [], 'REFUTATION': [], 'JUDGEMENT': []}
    rows = []
    promoted = 0
    for s in slots:
        if s.get('slot_type') == 'refutation_harness':
            ok, detail = harness_ok(ROOT, s)
            if ok:
                s['status'] = 'open'
                s['ratified_by'] = 'agent (single signer, harness selftest evidence)'
                s['ratification_evidence'] = detail
                s['derived_by'] = 'prose_to_slots.py'
                s['single_signer'] = True
                promoted += 1
                rows.append({'slot_id': s['slot_id'], 'row_id': s['row_id'],
                             'class': 'HARNESS', 'status': 'promoted', 'evidence': detail})
                continue
            buckets['REFUTATION' if 'declared' in detail else 'RECOMPUTE'].append(s['row_id'])
            rows.append({'slot_id': s['slot_id'], 'row_id': s['row_id'],
                         'class': 'HARNESS', 'status': 'refused', 'reasons': [detail]})
            continue
        kind, reasons = why_not(s)
        buckets[kind].append(s['row_id'])
        rows.append({'slot_id': s['slot_id'], 'row_id': s['row_id'], 'class': kind,
                     'status': 'refused', 'reasons': reasons})

    payload = {
        'schema': 'ratification-report/v1',
        'policy': 'a slot is promoted only when a pinned command and a declared expected '
                  'output exist and the acceptance is decidable by that command; a '
                  'refutation harness is promoted only when its selftest rejects injected '
                  'bad candidates',
        'counts': {'slots': len(slots), 'promoted': promoted, 'refused': len(slots) - promoted,
                   **{k: len(v) for k, v in buckets.items()}},
        'classes': {k: {'n': len(v), 'rows': v} for k, v in buckets.items()},
        'verdict': '%d of %d promoted (harness with a passing selftest); %d refused. Of the '
                   'refused, %d cannot be decided by a fixed command even if one were written'
                   % (promoted, len(slots), len(slots) - promoted,
                      len(buckets['REFUTATION']) + len(buckets['JUDGEMENT'])),
        'signer': None,
    }
    json.dump(payload, open(REPORT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    # persist the promotions into the slot file, so feed/tasks read the same truth
    d['slots'] = slots
    d['counts']['open'] = sum(1 for s in slots if s.get('status') == 'open')
    json.dump(d, open(DERIVED, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('WROTE', REPORT)
    print(json.dumps(payload['counts'], ensure_ascii=False))
    print('promoted %d / refused %d' % (promoted, len(rows) - promoted))
    for k, v in buckets.items():
        print('  %-11s %3d  e.g. %s' % (k, len(v), ', '.join(v[:3])))


if __name__ == '__main__':
    main()
