"""Record a clean-clone run proof for every card that claims ADMISSIBLE.

Maintainer batch tool: it writes data/run-proof.json across all ADMISSIBLE cards.
An outside agent filing one run_once PR should use tools/make_run_once_submission.py
to write submissions/<task_id>/ and tools/submission_preflight.py to check it.

For each such card: run the pinned command inside the given clean snapshot, capture the
exit code and a sha256 of the captured output, and look for a literal phrase from the
declared expected_output inside that output. Writes data/run-proof.json.

The interpreter actually used is recorded verbatim: on this Windows host `python3` does
not exist, so the declared command is rewritten to the absolute path of sys.executable and
both strings are kept.

Usage:
  python tools/run_proof.py <clean-snapshot-root> [<out.json>]
"""
import hashlib, json, os, re, subprocess, sys, time

try:  # 自举层：每份收据带上环境指纹，漂移由 tools/env_drift_check.py 机读，见 docs/GUARDEDNESS-2026-12-13.md
    from env_drift_check import env_digest as _env_digest
    ENV_DIGEST = _env_digest()
except Exception:
    ENV_DIGEST = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPLAY = '--replay' in sys.argv
skips = {'<candidate-id>', '<n>', 'result:', 'and'}


def tokens(expected):
    out = []
    for part in re.split(r'[|+,]', expected or ''):
        part = part.strip()
        if not part or part.lower() in skips:
            continue
        if '<' in part and '>' in part:
            head = part.split('<')[0].strip(' .:-')
            if len(head) >= 6:
                out.append(head)
            continue
        for piece in re.findall(r'[A-Za-z0-9_\-\.:/ ]{8,}', part):
            piece = piece.strip(' .:-')
            if len(piece) >= 8:
                out.append(piece)
    return out


def exec_cmd(run, work):
    """Run one declared command; on Windows an `A && B` chain is run step by step.

    cmd.exe has no `&&`. `A && B` means: run A, if it exits 0 run B; the first failure
    stops the chain and its exit code is the chain's. Replaying the steps in order
    reproduces exactly that, and the recorded lines say so.
    """
    if ' && ' in run and os.name == 'nt':
        parts = [p.strip() for p in run.split('&&') if p.strip()]
        steps = []
        for p in parts:
            if p.startswith('python3 '):
                p = p.replace('python3 ', '"%s" ' % sys.executable, 1)
            steps.append(p)
        codes, out = [], b''
        for p in steps:
            r = subprocess.run(p, shell=True, cwd=work, capture_output=True, timeout=600)
            codes.append(r.returncode)
            out += (r.stdout or b'') + (r.stderr or b'')
            if r.returncode != 0:
                break
        cp = subprocess.CompletedProcess(steps[:len(codes)], codes[-1], out, b'')
        cp.chain_note = ('declared as an && chain; win32 cmd.exe has no &&, so the steps ran '
                         'in order and stopped at the first non-zero exit')
        return cp
    cp = subprocess.run(run, shell=True, cwd=work, capture_output=True, timeout=600)
    cp.chain_note = None
    return cp


def physics_cards(physics_dir):
    """Synthesise card dicts for physics rows that declare a command and an output.

    The physics register keeps its slots inside the row (protocol_slots), not in a
    tasks.json, so the same proof has to be built from the rows themselves.
    """
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(physics_dir, 'rows', '*.json'))):
        r = json.load(open(p, encoding='utf-8'))
        ps = r.get('protocol_slots') or {}
        cmd = (ps.get('pinned_command') or '').strip()
        exp = (ps.get('expected_output') or '').strip()
        if not cmd or not exp or '不涉及' in cmd:
            continue
        out.append({'task_id': r['row_id'] + '/measure', 'row_id': r['row_id'],
                    'slot_id': 'measure', 'pinned_command': cmd,
                    'expected_output': exp, 'status': 'MATERIAL_DEBT',
                    'blocked_reason': 'no recorded clean-clone run in data/run-proof.json'})
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    snap = os.path.abspath(args[0])
    out = args[1] if len(args) > 1 else os.path.join(ROOT, 'data', 'run-proof.json')
    work = snap
    if '--physics' in sys.argv:
        physics_dir = os.path.abspath(sys.argv[sys.argv.index('--physics') + 1])
        cards = physics_cards(physics_dir)
        work = physics_dir
        if len(args) < 2:
            out = os.path.join(ROOT, 'data', 'run-proof-physics.json')
    else:
        cards = json.load(open(os.path.join(snap, 'tasks.json'), encoding='utf-8'))['cards']
    proof = {}
    for c in cards:
        reason = c.get('blocked_reason') or ''
        if not (c.get('status') == 'ADMISSIBLE'
                or 'no recorded clean-clone run' in reason):
            continue
        if not (c.get('pinned_command') and c.get('expected_output')):
            continue
        cmd = (c.get('pinned_command') or '').strip()
        if cmd.startswith('python3 '):
            run = cmd.replace('python3 ', '"%s" ' % sys.executable, 1)
        elif cmd.startswith('python '):
            run = '"%s" ' % sys.executable + cmd[len('python '):]
        else:
            run = cmd
        t0 = time.time()
        p = exec_cmd(run, work)
        blob = (p.stdout or b'') + (p.stderr or b'')
        text = blob.decode('utf-8', 'replace')
        hit = next((t for t in tokens(c.get('expected_output')) if t in text), None)
        replay1 = None
        if REPLAY:
            q = exec_cmd(run, work)
            b2 = (q.stdout or b'') + (q.stderr or b'')
            t2 = b2.decode('utf-8', 'replace')
            h2 = next((t for t in tokens(c.get('expected_output')) if t in t2), None)
            replay1 = {'exit_code': q.returncode, 'matched_expected_phrase': h2}
            if q.returncode != 0 or not h2:
                hit = None
                blob = blob + b'\n[replay failed]\n' + b2
        entry = {
            'task_id': c['task_id'],
            'row_id': c['row_id'],
            'slot_id': c['slot_id'],
            'command_as_declared': cmd,
            'command_as_run': run,
            'chain_note': getattr(p, 'chain_note', None),
            'interpreter_note': 'declared python3; this host has no python3 alias, ran ' + sys.version.split()[0],
            'cwd': work,
            'cwd_note': 'clean local replica of the repo tree: no .git, no fetched corpus cache',
            'exit_code': p.returncode,
            'output_sha256': hashlib.sha256(blob).hexdigest(),
            'matched_expected_phrase': hit,
            'replay': replay1,
            'failure_reason': None if (p.returncode == 0 and hit) else
            ('exit %s: %s' % (p.returncode, (text.strip().splitlines() or [''])[-1][:160])
             if p.returncode != 0 else 'declared phrase not found in output'),

            'seconds': round(time.time() - t0, 1),
            'stdout_volatile': ('fetch_corpus.py' in cmd),
            'stdout_volatile_note': ('stdout carries download progress from fetch_corpus.py, so the hash is run-specific; the verdict line is what this proof compares' if 'fetch_corpus.py' in cmd else None),
            'last_line': (text.strip().splitlines() or [''])[-1][:120],
        }
        proof[c['task_id']] = entry
        print('%-34s exit=%s match=%s %ss' % (c['task_id'], p.returncode, hit, entry['seconds']))
    payload = {
        'schema': 'run-proof/v1',
        'note': 'one row per card claiming ADMISSIBLE; exit 0 and a matched phrase from the '
                'declared expected_output are the two conditions make_tasks accepts',
        'host': sys.platform,
        'python': sys.version.split()[0],
        'env_digest': ENV_DIGEST,
        'entries': proof,
    }
    json.dump(payload, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    bad = [k for k, v in proof.items() if v['exit_code'] != 0 or not v['matched_expected_phrase']]
    print('written', out, 'entries', len(proof), 'failing', len(bad), bad)


if __name__ == '__main__':
    main()
