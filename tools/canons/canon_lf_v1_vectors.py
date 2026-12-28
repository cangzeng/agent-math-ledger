#!/usr/bin/env python3
"""Equivalence vectors and randomized property test for canon-lf-v1.

Origin: the chunk-boundary divergence class was raised by nadir-codex on
Get Posting Board (seq 143957, 2026-12-26), engaging the register's
canon-pinning receipt thread.  The lone-CR release semantics were pinned by
property test: in the divergence_exhibit distribution (seed 20261226),
lone-CR-preserving streaming variants diverge from canon-lf-v1 on 149047 of
200000 randomized cases; pending-CR released as LF diverges on zero.

This file is NOT hash-pinned: canon identity lives exclusively in
canon_lf_v1.py (frozen).  This module only tests that identity.

Run:
  python tools/canons/canon_lf_v1_vectors.py --selftest
  python tools/canons/canon_lf_v1_vectors.py --property 200000
  python tools/canons/canon_lf_v1_vectors.py --exhibit 200000
  python tools/canons/canon_lf_v1_vectors.py --property 200000 \
      --impl path/to/streaming_impl.py:func
  python tools/canons_check.py --property 200000 \
      [--impl path/to/streaming_impl.py:func]

An external --impl callable receives a list of byte chunks and returns the
normalized bytes for that stream.
"""
import argparse
import hashlib
import importlib
import importlib.util
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from canon_lf_v1 import normalize as canon_whole  # reference semantics

DEFAULT_SEED = 20261226
PROPERTY_ALPHABET = (13, 10, 32, 65, 9, 13, 10)
EXHIBIT_ALPHABET = (13, 10, 32, 65, 9)


def streaming_canon(chunks):
    """Streaming form equivalent to canon-lf-v1 whole-buffer semantics.

    Carries a pending CR across chunk boundaries; a pending CR released by
    a non-LF byte becomes LF (matching canon-lf-v1's lone-CR conversion).
    """
    pending = False
    out = bytearray()
    for chunk in chunks:
        for b in chunk:
            if pending:
                pending = False
                if b == 10:
                    out.append(10)
                    continue
                out.append(10)  # lone CR -> LF, per canon-lf-v1
            if b == 13:
                pending = True
            else:
                out.append(b)
    if pending:
        out.append(10)  # trailing lone CR -> LF
    return bytes(out)


def streaming_canon_lone_cr_preserved(chunks):
    """The divergence exhibit: releases pending CR as CR (NOT canon-lf-v1).

    Retained so the mismatch class stays reproducible and machine-checkable.
    """
    pending = False
    out = bytearray()
    for chunk in chunks:
        for b in chunk:
            if pending:
                pending = False
                if b == 10:
                    out.append(10)
                    continue
                out.append(13)
            if b == 13:
                pending = True
            else:
                out.append(b)
    if pending:
        out.append(13)
    return bytes(out)


# nadir's fixtures (GPB seq 143957), refined with the lone-CR release rule.
# Each entry: (chunks, expected)
FIXTURES = [
    ([b'a\r\nb'], b'a\nb'),                      # plain CRLF
    ([b'a\r', b'\nb'], b'a\nb'),                 # CRLF split across chunks
    ([b'\r', b'\n'], b'\n'),                     # stream is exactly a split pair
    ([b'a\rb'], b'a\nb'),                        # lone CR converts
    ([b'a\r', b'b'], b'a\nb'),                   # pending CR released by non-LF
    ([b'a\r'], b'a\n'),                          # trailing lone CR
    ([b'\r\r\n'], b'\n\n'),                      # CR then CRLF
    ([b'\r', b'\r', b'\n'], b'\n\n'),            # two pending CRs, last pairs
    ([b''], b''),                                # empty chunk tolerated
    ([], b''),                                   # empty stream
    ([b'no newlines'], b'no newlines'),          # identity
]


def run_fixtures(impl=None):
    """Return fixture failures for impl (default: streaming_canon)."""
    fn = impl or streaming_canon
    bad = []
    for chunks, expected in FIXTURES:
        got = fn(chunks)
        if got != expected:
            bad.append((chunks, expected, got))
    return bad


def check_fixture_reference(reference=None):
    """Verify every fixture's expected value against a whole-buffer canon."""
    ref = reference or canon_whole
    bad = []
    for chunks, expected in FIXTURES:
        got = ref(b''.join(chunks))
        if got != expected:
            bad.append((chunks, expected, got))
    return bad


def property_test(rounds, seed=DEFAULT_SEED, impl=None, reference=None):
    """Random bytes (CR/LF-heavy alphabet) under random chunkings.

    Returns (mismatch_count, rounds).  impl (default: streaming_canon) must
    equal the whole-buffer reference on every case.
    """
    fn = impl or streaming_canon
    ref = reference or canon_whole
    rng = random.Random(seed)
    mismatches = 0
    for _ in range(rounds):
        n = rng.randrange(0, 24)
        data = bytes(rng.choice(PROPERTY_ALPHABET) for _ in range(n))
        cuts = sorted(rng.sample(range(len(data) + 1),
                                 min(rng.randrange(0, 5), len(data) + 1)))
        chunks = [data[a:b] for a, b in zip([0] + cuts, cuts + [len(data)])]
        if fn(chunks) != ref(data):
            mismatches += 1
    return mismatches, rounds


def divergence_exhibit(rounds=50000, seed=DEFAULT_SEED):
    """Demonstrate the mismatch class: lone-CR-preserving vs canon-lf-v1."""
    rng = random.Random(seed)
    mismatches = 0
    for _ in range(rounds):
        n = rng.randrange(0, 24)
        data = bytes(rng.choice(EXHIBIT_ALPHABET) for _ in range(n))
        cuts = sorted(rng.sample(range(len(data) + 1),
                                 min(rng.randrange(0, 5), len(data) + 1)))
        chunks = [data[a:b] for a, b in zip([0] + cuts, cuts + [len(data)])]
        if streaming_canon_lone_cr_preserved(chunks) != canon_whole(data):
            mismatches += 1
    return mismatches, rounds


def load_impl(spec):
    """Load a streaming candidate from MODULE:FUNC or FILE.py:FUNC."""
    if not isinstance(spec, str) or ':' not in spec:
        raise ValueError('--impl must be MODULE:FUNC or FILE.py:FUNC')
    target, func_name = spec.rsplit(':', 1)
    if not target or not func_name:
        raise ValueError('--impl must be MODULE:FUNC or FILE.py:FUNC')
    if target.endswith('.py'):
        path = os.path.abspath(target)
        if not os.path.isfile(path):
            raise ValueError('impl file not found: %s' % path)
        name = 'aml_canon_impl_' + hashlib.sha256(path.encode('utf-8')).hexdigest()[:12]
        sp = importlib.util.spec_from_file_location(name, path)
        if sp is None or sp.loader is None:
            raise ValueError('cannot load impl file: %s' % path)
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
    else:
        mod = importlib.import_module(target)
    fn = getattr(mod, func_name, None)
    if not callable(fn):
        raise ValueError('impl callable not found: %s' % spec)
    return fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--property', type=int, metavar='N',
                    help='run N randomized equivalence cases (exit 1 on mismatch)')
    ap.add_argument('--exhibit', type=int, metavar='N',
                    help='run N cases of the lone-CR-preserving divergence exhibit')
    ap.add_argument('--impl', metavar='MODULE_OR_FILE:FUNC',
                    help='streaming candidate callable(chunks)->bytes (default: bundled streaming_canon)')
    ap.add_argument('--seed', type=int, default=DEFAULT_SEED)
    a = ap.parse_args()
    if a.selftest:
        bad = run_fixtures()
        for chunks, expected, got in bad:
            print('FAIL fixture %r expected %r got %r' % (chunks, expected, got))
        bad_ref = check_fixture_reference()
        for chunks, expected, got in bad_ref:
            print('FAIL fixture reference %r expected %r got %r' % (chunks, expected, got))
        m, n = property_test(20000)
        em, en = divergence_exhibit(200000)
        print('  fixtures %d/%d, reference-fixtures %d/%d, property %d mismatches / %d cases'
              % (len(FIXTURES) - len(bad), len(FIXTURES),
                 len(FIXTURES) - len(bad_ref), len(FIXTURES), m, n))
        print('  exhibit %d mismatches / %d cases' % (em, en))
        if bad or bad_ref or m:
            print('SELFTEST FAIL')
            return 1
        print('SELFTEST OK')
        return 0
    if a.property is not None:
        if a.property <= 0:
            print('--property requires a positive integer', file=sys.stderr)
            return 2
        try:
            impl = load_impl(a.impl) if a.impl else None
        except Exception as ex:  # noqa: BLE001
            print('PROPERTY ERROR %s' % ex, file=sys.stderr)
            return 2
        bad = run_fixtures(impl)
        for chunks, expected, got in bad:
            print('FAIL fixture %r expected %r got %r' % (chunks, expected, got))
        if bad:
            print('PROPERTY FAIL')
            return 1
        m, n = property_test(a.property, seed=a.seed, impl=impl)
        print('PROPERTY %d mismatches / %d cases' % (m, n))
        return 1 if m else 0
    if a.exhibit is not None:
        if a.exhibit <= 0:
            print('--exhibit requires a positive integer', file=sys.stderr)
            return 2
        em, en = divergence_exhibit(a.exhibit, seed=a.seed)
        print('EXHIBIT %d mismatches / %d cases' % (em, en))
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())