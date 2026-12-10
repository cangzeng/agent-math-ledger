"""Verifier for ROW-2026-0148 (TQ-6, Truncation D:8.6-Second): the coefficient of the O(delta)
relative remainder in the leading two-tube intersection volume.

The receipt is a registered tube family where the proposed coefficient falls outside the
recomputed remainder interval. So a candidate supplies, per delta, the measured relative
remainder, and this verifier recomputes the coefficient c_k = remainder_k / delta_k exactly.
If the proposed c falls outside the interval spanned by the c_k, the candidate refutes it.

Everything is rational: remainder and delta are read as exact fractions, never floats.
"""
from fractions import Fraction


def _f(v):
    if isinstance(v, bool):
        raise ValueError('bool is not a number')
    return Fraction(str(v))


def verify(cand):
    rows = cand.get('rows')
    if not isinstance(rows, list) or not rows:
        raise ValueError('candidate needs rows[] of {delta, relative_remainder}')
    proposed = _f(cand.get('proposed_coefficient'))

    cs = []
    for i, r in enumerate(rows):
        delta = _f(r['delta'])
        if delta <= 0:
            return {'verdict': 'MALFORMED_VALUE',
                    'detail': 'row %d has non-positive delta' % i}
        rem = _f(r['relative_remainder'])
        cs.append((delta, rem, rem / delta))

    lo = min(c for _, _, c in cs)
    hi = max(c for _, _, c in cs)
    if proposed < lo or proposed > hi:
        return {'verdict': 'REFUTES',
                'detail': 'proposed coefficient %s outside the recomputed interval [%s, %s] '
                          'over %d delta values' % (proposed, lo, hi, len(cs))}
    return {'verdict': 'RECEIPT_OK',
            'detail': 'proposed coefficient %s inside the recomputed interval [%s, %s] over %d '
                      'delta values' % (proposed, lo, hi, len(cs))}
