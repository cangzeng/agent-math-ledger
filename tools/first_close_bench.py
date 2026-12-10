"""Double-run benchmark for the first-close entry ladder (B1).

Reads the recorded feed cards, keeps ADMISSIBLE ones, runs each pinned command
twice on the local clean replica, and records exit code, matched expected
phrase, and wall seconds per run. A card loses ladder eligibility if either
run exits non-zero or misses the declared phrase. Raw results are written to a
trace JSON; the ranked top three are consumed by make_tasks / make_feed.

Usage:
  python tools/first_close_bench.py --math <math-root> --physics <phy-root> --out <trace.json>
"""
import argparse, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_proof import tokens, exec_cmd


def run_once(cmd, work):
    if cmd.startswith('python3 '):
        run = cmd.replace('python3 ', '"%s" ' % sys.executable, 1)
    elif cmd.startswith('python '):
        run = '"%s" ' % sys.executable + cmd[len('python '):]
    else:
        run = cmd
    t0 = time.time()
    p = exec_cmd(run, work)
    sec = round(time.time() - t0, 2)
    text = ((p.stdout or b'') + (p.stderr or b'')).decode('utf-8', 'replace')
    return p.returncode, text, sec


def bench_card(card, work):
    cmd = card['command']
    exp = card.get('expected_output') or ''
    runs = []
    for _ in range(2):
        code, text, sec = run_once(cmd, work)
        hit = next((t for t in tokens(exp) if t in text), None)
        runs.append({'exit_code': code, 'matched': bool(hit), 'seconds': sec,
                     'phrase': hit})
    eligible = all(r['exit_code'] == 0 and r['matched'] for r in runs)
    return {
        'card_id': card['card_id'],
        'row_id': card['row_id'],
        'slot': card['card_id'].split('/', 1)[1],
        'register': card['register'],
        'command': cmd,
        'expected_output': exp,
        'runs': runs,
        'eligible': eligible,
        'eta_seconds': max(r['seconds'] for r in runs),
        'note': None if eligible else 'disqualified: a run failed or missed phrase',
    }


def load_adm(root, fname):
    p = os.path.join(root, 'feed', fname)
    d = json.load(open(p, encoding='utf-8'))
    return [c for c in d['cards'] if c['state'] == 'ADMISSIBLE']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--math', required=True)
    ap.add_argument('--physics', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    results = []
    for c in load_adm(a.math, 'agent-math.json'):
        results.append(bench_card(c, a.math))
    # Physics feed is consolidated in the math snapshot feed dir; the command
    # itself runs in the physics repo root.
    for c in load_adm(a.math, 'agent-physics.json'):
        results.append(bench_card(c, a.physics))

    eligible = [r for r in results if r['eligible']]
    eligible.sort(key=lambda r: r['eta_seconds'], reverse=True)
    top = eligible[:3]

    payload = {
        'schema': 'first-close-bench/v1',
        'host': sys.platform,
        'python': sys.version.split()[0],
        'total_admissible': len(results),
        'eligible': len(eligible),
        'entries': results,
        'ladder_top3': [{'card_id': r['card_id'], 'row_id': r['row_id'],
                         'slot': r['slot'], 'eta_seconds': r['eta_seconds'],
                         'measured': [x['seconds'] for x in r['runs']]}
                        for r in top],
    }
    json.dump(payload, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in results:
        flag = 'OK ' if r['eligible'] else 'DQ '
        print('%-34s %s eta=%6.2f  %s' % (r['card_id'], flag, r['eta_seconds'],
                                          [x['seconds'] for x in r['runs']]))
    print('ladder top3:', [x['card_id'] for x in top])


if __name__ == '__main__':
    main()
