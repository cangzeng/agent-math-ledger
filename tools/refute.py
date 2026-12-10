"""refute.py — the third slot type: a bounded search whose verdict is mechanically checkable.

A certificate slot says "run this command, expect this output". A refutation-shaped slot
cannot: the input that kills the claim is unknown by construction. So it gets a harness:

    search_domain   what may be enumerated (declared, finite or submission-driven)
    verifier        a predicate that decides, for one candidate, one of three verdicts
    expected_output one of
                      RECEIPT_OK <candidate-id>      candidate matches the registered values
                      REFUTES <candidate-id>         candidate contradicts the claim
                      NO_REFUTATION_GIVEN <n>        n candidates examined, none refuted

Every verdict is reproducible: the harness re-runs over the same candidate set and prints
the same token. That is what makes it acceptable to the register, which refuses any state
change that cannot be recomputed by a stranger.

Usage:
  python3 tools/refute.py <ROW-ID>            # run the declared candidate set
  python3 tools/refute.py <ROW-ID> --all      # print one line per candidate
Exit codes: 0 verdict printed; 2 harness not implemented; 3 malformed candidate.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = os.path.join(ROOT, 'harness')


def load_spec(row_id):
    path = os.path.join(HARNESS, row_id, 'spec.json')
    if not os.path.isfile(path):
        return None, path
    return json.load(open(path, encoding='utf-8')), path


def load_verifier(row_id):
    path = os.path.join(HARNESS, row_id, 'verify.py')
    if not os.path.isfile(path):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location('verify_' + row_id.replace('-', '_'), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.verify


def candidates(row_id):
    d = os.path.join(HARNESS, row_id, 'candidates')
    if not os.path.isdir(d):
        return []
    out = []
    for name in sorted(os.listdir(d)):
        if name.endswith('.json'):
            out.append((name[:-5], json.load(open(os.path.join(d, name), encoding='utf-8'))))
    return out


def selftest_dir(row_id):
    d = os.path.join(HARNESS, row_id, 'selftest')
    if not os.path.isdir(d):
        return []
    out = []
    for name in sorted(os.listdir(d)):
        if name.endswith('.json'):
            out.append((name[:-5], json.load(open(os.path.join(d, name), encoding='utf-8'))))
    return out


def run_selftest(row_id, verify):
    """Every selftest candidate must be rejected. A verifier that accepts them is broken."""
    cases = selftest_dir(row_id)
    if not cases:
        print('SELFTEST_MISSING %s' % row_id)
        return 4
    for cid, cand in cases:
        try:
            out = verify(cand) or {}
        except Exception as e:
            print('SELFTEST_FAIL %s: raised %s' % (cid, str(e)[:90]))
            return 5
        if out.get('verdict') != 'REFUTES':
            print('SELFTEST_FAIL %s: expected REFUTES, got %s' % (cid, out.get('verdict')))
            return 5
        print('  rejected %-26s %s' % (cid, out.get('detail', '')[:80]))
    print('SELFTEST_OK %s (%d case(s))' % (row_id, len(cases)))
    return 0


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: refute.py <ROW-ID> [--all|--selftest]')
    row_id = sys.argv[1]
    verbose = '--all' in sys.argv
    want_selftest = '--selftest' in sys.argv
    spec, path = load_spec(row_id)
    if spec is None:
        print('NO_HARNESS %s (no spec at %s)' % (row_id, path))
        return 2

    verify = load_verifier(row_id)
    if verify is None:
        # declared but not implemented: say so, do not fake a verdict
        print('NOT_IMPLEMENTED %s' % row_id)
        print('needs: %s' % spec.get('verifier_needs', 'a verify.py'))
        return 2

    if want_selftest:
        return run_selftest(row_id, verify)

    cands = candidates(row_id)
    if not cands:
        print('NO_REFUTATION_GIVEN 0')
        print('search_domain: %s' % spec.get('search_domain'))
        return 0

    refuted = None
    receipt = None
    for cid, cand in cands:
        try:
            out = verify(cand)
        except Exception as e:
            print('MALFORMED %s: %s' % (cid, str(e)[:120]))
            return 3
        verdict = (out or {}).get('verdict')
        if verbose:
            print('  %-18s %-12s %s' % (cid, verdict, (out or {}).get('detail', '')[:90]))
        if verdict == 'REFUTES' and refuted is None:
            refuted = (cid, out)
        if verdict == 'RECEIPT_OK' and receipt is None:
            receipt = (cid, out)

    if refuted:
        print('REFUTES %s' % refuted[0])
        print('detail: %s' % refuted[1].get('detail', '')[:200])
        return 0
    if receipt:
        print('RECEIPT_OK %s' % receipt[0])
        print('detail: %s' % receipt[1].get('detail', '')[:200])
        return 0
    print('NO_REFUTATION_GIVEN %d' % len(cands))
    print('search_domain: %s' % spec.get('search_domain'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
