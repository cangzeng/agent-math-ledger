"""Verifier for ROW-2026-0134 (Q2, Hopf A:D-3): exact power of the divergence factor.

The receipt is "exact integer/rational arithmetic over the registered scale ladder; floating
point is cross-check only, never evidence". So this verifier only decides integer powers:
for a geometric ladder with ratio 2, a quantity that scales as n^p satisfies
v_{k+1} = 2^p * v_k exactly. If p is not an integer, 2^p is irrational and exact comparison
is impossible — the harness refuses instead of pretending, because a float comparison here
would be exactly the thing the paper forbids as evidence.
"""
from fractions import Fraction


def _f(v):
    if isinstance(v, bool):
        raise ValueError('bool is not a value')
    return Fraction(str(v))


def verify(cand):
    ladder = cand.get('ladder')
    if not isinstance(ladder, list) or len(ladder) < 2:
        raise ValueError('candidate needs ladder[] with at least two {scale, value} entries')
    values = [_f(e['value']) for e in ladder]
    scales = [_f(e['scale']) for e in ladder]
    for i in range(len(scales) - 1):
        if scales[i + 1] != 2 * scales[i]:
            return {'verdict': 'MALFORMED_SCALE',
                    'detail': 'ladder ratio is not 2 at step %d: %s -> %s'
                              % (i, scales[i], scales[i + 1])}

    p = _f(cand.get('declared_power'))
    if p.denominator != 1:
        return {'verdict': 'REFUSED_NONINTEGER_POWER',
                'detail': 'declared power %s is not an integer: 2^p is irrational and exact '
                          'comparison is impossible' % p}

    expected = Fraction(2) ** int(p)
    for i in range(len(values) - 1):
        if values[i] == 0:
            return {'verdict': 'MALFORMED_VALUE',
                    'detail': 'zero value at step %d: ratio undefined' % i}
        ratio = values[i + 1] / values[i]
        if ratio != expected:
            return {'verdict': 'REFUTES',
                    'detail': 'step %d: recomputed ratio %s, stated power %s predicts %s'
                              % (i, ratio, p, expected)}
    return {'verdict': 'RECEIPT_OK',
            'detail': 'all %d steps satisfy v_(k+1)/v_k = 2^%s exactly' % (len(values) - 1, p)}
