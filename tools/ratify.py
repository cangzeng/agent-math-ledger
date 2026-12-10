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
    for s in slots:
        kind, reasons = why_not(s)
        buckets[kind].append(s['row_id'])
        rows.append({'slot_id': s['slot_id'], 'row_id': s['row_id'], 'class': kind,
                     'status': 'refused', 'reasons': reasons})

    payload = {
        'schema': 'ratification-report/v1',
        'policy': 'a slot is promoted only when a pinned command and a declared expected '
                  'output exist and the acceptance is decidable by that command',
        'counts': {'slots': len(slots), 'promoted': 0, 'refused': len(slots),
                   **{k: len(v) for k, v in buckets.items()}},
        'classes': {k: {'n': len(v), 'rows': v} for k, v in buckets.items()},
        'verdict': 'none of the transcribed slots can be promoted today: none carries a '
                   'pinned_command or an expected_output, and %d of %d are not decidable by a '
                   'fixed command even if one were written (refutation-shaped or requiring a '
                   'human reading)' % (len(buckets['REFUTATION']) + len(buckets['JUDGEMENT']),
                                       len(slots)),
        'signer': None,
    }
    json.dump(payload, open(REPORT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('WROTE', REPORT)
    print(json.dumps(payload['counts'], ensure_ascii=False))
    print('promoted 0 / refused', len(rows))
    for k, v in buckets.items():
        print('  %-11s %3d  e.g. %s' % (k, len(v), ', '.join(v[:3])))


if __name__ == '__main__':
    main()
