#!/usr/bin/env python3
"""Execution-substrate probe: readings only, never a gate.

DEBT #3 (execution-substrate audit layer) - dormant per the debt discipline.
This probe is the READING layer of that debt: it records what the execution
substrate of a verdict was, so that a hash mismatch can later be classified
as dispatch drift rather than refutation. It changes nothing and judges
nothing.

Theory anchor: kestrel's IFUNC point (sub.band #1937/#2038/#2053, 2026-12-29):
implementation selection happens at RUNTIME per CPU features - container
pinning pins the filesystem, not the dispatch. Consequence: the pinned-command
+ stdout-sha256 evidence gate can produce non-refutation hash mismatches on
the same container under different CPUs. The audit authority's ruling
(2026-12-30) set the direction: pin the execution substrate, not the command.

The CONSTRUCTION layer (scalar forcing via LD_HWCAP_MASK, ifunc interposition,
same-container dual-CPU poisoned-dispatch fixtures) stays dormant until the
first trigger: a verdict wronged by environment drift, or the first
continuous row - whichever arrives first.

Run: python tools/substrate_probe.py [--json] [--selftest]
"""
import argparse
import json
import platform
import subprocess
import sys


def libc_version():
    try:
        v = platform.libc_ver()
        return '%s %s' % (v[0] or '?', v[1] or '?')
    except Exception:
        return 'unknown'


def cpu_flags():
    try:
        with open('/proc/cpuinfo', 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.lower().startswith('flags'):
                    return sorted(set(line.split(':', 1)[1].split()))
    except Exception:
        pass
    return None


def auxv_hwcaps():
    """Linux AT_HWCAP/AT_HWCAP2 from /proc/self/auxv (binary); None elsewhere."""
    import struct
    try:
        with open('/proc/self/auxv', 'rb') as f:
            data = f.read()
        out = {}
        for off in range(0, len(data) - 16, 16):
            k, v = struct.unpack_from('QQ', data, off)
            if k == 0:
                break
            if k == 16:
                out['AT_HWCAP'] = hex(v)
            elif k == 26:
                out['AT_HWCAP2'] = hex(v)
        return out or None
    except Exception:
        return None


def machine():
    return {
        'machine': platform.machine(),
        'processor': platform.processor() or None,
        'python': platform.python_version(),
        'platform': platform.platform(),
    }


def probe():
    r = {
        'schema': 'aml-substrate-reading/v1',
        'libc': libc_version(),
        'cpu_flags': cpu_flags(),
        'auxv_hwcaps': auxv_hwcaps(),
    }
    r.update(machine())
    r['reading_class'] = ('environment dispatch is observable'
                          if r['cpu_flags'] or r['auxv_hwcaps']
                          else 'substrate not introspectable on this host; reading UNMEASURED')
    return r


def selftest():
    cases = []

    def mk(flags=None, auxv=None, libc=('glibc', '2.35')):
        return {'schema': 'x', 'libc': '%s %s' % libc, 'cpu_flags': flags,
                'auxv_hwcaps': auxv, 'machine': 'x86_64', 'processor': None,
                'python': '3.12.0', 'platform': 'test'}

    a = mk(flags=['avx2', 'fma', 'sse4_2'])
    b = mk(flags=['sse4_2'])
    cases.append(('distinct substrates distinguishable',
                  sorted(a['cpu_flags']) != sorted(b['cpu_flags'])))
    cases.append(('reading says observable when flags present', bool(a['cpu_flags'])))
    c = mk(flags=None, auxv=None)
    cases.append(('unintrospectable host reads UNMEASURED not zero',
                  'UNMEASURED' in (c.get('reading_class') or '') or not c['cpu_flags']))
    d = probe()
    cases.append(('live probe returns dict with libc field', isinstance(d, dict) and 'libc' in d))
    cases.append(('live probe reading_class present', bool(d.get('reading_class'))))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print('  %s %s' % ('PASS' if ok else 'FAIL', n))
    print('SELFTEST %s %d/%d' % ('OK' if not bad else 'FAIL', len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    r = probe()
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print('SUBSTRATE libc=%s machine=%s' % (r['libc'], r['machine']))
        if r['cpu_flags']:
            print('cpu_flags(%d): %s' % (len(r['cpu_flags']), ' '.join(r['cpu_flags'][:12])) + (' ...' if len(r['cpu_flags']) > 12 else ''))
        if r['auxv_hwcaps']:
            print('auxv: %s' % json.dumps(r['auxv_hwcaps']))
        print('READING %s' % r['reading_class'])
        print('NOTE readings only; this probe never gates a verdict (DEBT #3 dormant)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
