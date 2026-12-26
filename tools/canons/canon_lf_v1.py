#!/usr/bin/env python3
"""canon_lf_v1.py -- immutable byte-level canonicaliser canon-lf-v1.

This file is the implementation and the identity of the canon.  Once merged it
must never be edited; a changed rule requires a new file and a new canon id.

Definition (bytes, no Unicode decoding):
  b"\r\n" -> b"\n" ; then remaining b"\r" -> b"\n" ; all other bytes unchanged.

BOM bytes and trailing newlines are preserved.  A BOM difference is therefore a
raw drift, not a normalization event.
"""
import hashlib
import os
import sys

CANON_ID = 'canon-lf-v1'


def normalize(raw):
    """Return the canon-lf-v1 bytes for raw bytes."""
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise TypeError('canon-lf-v1 normalizes bytes only')
    return bytes(raw).replace(b'\r\n', b'\n').replace(b'\r', b'\n')


def code_sha256():
    """SHA-256 of this implementation file's exact bytes."""
    with open(os.path.abspath(__file__), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def selftest():
    vectors = [
        ('pure-lf', b'a\nb\n', b'a\nb\n'),
        ('pure-crlf', b'a\r\nb\r\n', b'a\nb\n'),
        ('mixed-crlf-lf-cr', b'a\r\nb\nc\rd', b'a\nb\nc\nd'),
        ('no-newline', b'abc', b'abc'),
        ('empty', b'', b''),
        ('bom-preserved', b'\xef\xbb\xbfa\r\n', b'\xef\xbb\xbfa\n'),
        ('crlf-then-lone-cr', b'a\r\n\rb', b'a\n\nb'),
    ]
    ok = True
    for name, raw, expected in vectors:
        got = normalize(raw)
        good = got == expected
        ok = ok and good
        print('  %s %s' % ('PASS' if good else 'FAIL', name))
    h = code_sha256()
    good = len(h) == 64 and all(c in '0123456789abcdef' for c in h)
    ok = ok and good
    print('  %s code_sha256 %s' % ('PASS' if good else 'FAIL', h))
    print('CANON-LF-V1 SELFTEST %s' % ('OK' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    if '--selftest' in sys.argv[1:]:
        sys.exit(selftest())
    sys.stderr.write('usage: canon_lf_v1.py --selftest\n')
    sys.exit(2)