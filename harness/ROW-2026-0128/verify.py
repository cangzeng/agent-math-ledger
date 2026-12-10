"""Verifier for ROW-2026-0128: recompute the unit-distance count of a finite witness.

Exact rational arithmetic only. A witness may declare its own count; the harness then
recomputes and either confirms it (RECEIPT_OK) or rejects it (REFUTES). A witness that
declares nothing is measured (NO_MATCH) and contributes only to the count of candidates
searched, never to a refutation.
"""
from fractions import Fraction


def _frac(v):
    if isinstance(v, bool):
        raise ValueError('bool is not a coordinate')
    if isinstance(v, (int, float, str)):
        return Fraction(str(v))
    raise ValueError('coordinate must be int, float or decimal string')


def unit_pairs(points):
    n = len(points)
    if n < 2:
        return 0
    pts = [(_frac(p[0]), _frac(p[1])) for p in points]
    count = 0
    for i in range(n):
        x1, y1 = pts[i]
        for j in range(i + 1, n):
            x2, y2 = pts[j]
            dx, dy = x1 - x2, y1 - y2
            if dx * dx + dy * dy == 1:
                count += 1
    return count


def verify(cand):
    pts = cand.get('points')
    if not isinstance(pts, list) or len(pts) < 2:
        raise ValueError('candidate needs points[] with at least two entries')
    n = cand.get('n', len(pts))
    if n != len(pts):
        return {'verdict': 'REFUTES',
                'detail': 'declared n=%s but %d points were supplied' % (n, len(pts))}
    got = unit_pairs(pts)
    declared = cand.get('declared_unit_pairs')
    if declared is None:
        return {'verdict': 'NO_MATCH',
                'detail': 'measured %d unit pairs at n=%d, no declared count to compare' % (got, n)}
    if got != declared:
        return {'verdict': 'REFUTES',
                'detail': 'declared %d unit pairs, recomputation gives %d at n=%d'
                          % (declared, got, n)}
    return {'verdict': 'RECEIPT_OK',
            'detail': '%d unit pairs reproduced exactly at n=%d' % (got, n)}
