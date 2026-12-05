#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Byte-level source-vs-construction check for ROW-2026-0130/0131.

Reads the PDF-extracted text (produced by workbuddy-pdf --format txt), asserts
that the exact source sentences describing the graph and lists are present, and
prints a canonical serialization of the graph/lists built by the verifier.
The sha256 of each source text file is printed so the comparison is pinned.

Usage: python factory/source_graph_bytes_check.py <partial.txt> <total.txt>
"""
import sys
import hashlib
import json
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import list_coloring_verifier as V

PARTIAL_ANCHORS = [
    "Let T1, T2, T3, T4 be pairwise disjoint triangles and",
    "and s2 be two new non-adjacent vertices that we call terminals and add all edges from the",
    "the terminals to non-private vertices of Ti",
    "L(s1) = {1, 2}",
    "L(s2) = {3, 4}",
    "every vertex of T1 has list {1, 3}",
    "every vertex of T2 has list {1, 4}",
    "every vertex of T3 has list {2, 3}",
    "every vertex of T4 has list {2, 4}",
]
TOTAL_ANCHORS = [
    "Let B1, B2, B3, B4 be four vertex-disjoint copies of K2,3",
    "There is exactly one edge between Bi and Bj",
    "it connects vi,j to vj,i",
    "It is clear that G is cubic,",
    "Colour all of the private vertices and the cross edges with colour 4",
    "assign the list {1, 2, 3, 4, 5} \\ {i} to every vertex and edge of Bi",
    "between B1 and B3 and between B2 and B4 have list {1, 2, 3, 4, 5} \\ {5}",
]


def norm(s):
    """PDF extraction inserts soft hyphens and line breaks; normalise only those."""
    return ' '.join(s.replace('\xad', '').split())


def main():
    if len(sys.argv) != 3:
        print('USAGE: source_graph_bytes_check.py <partial.txt> <total.txt>')
        return 2
    ptext = open(sys.argv[1], 'rb').read()
    ttext = open(sys.argv[2], 'rb').read()
    pn, tn = norm(ptext.decode('utf-8', 'replace')), norm(ttext.decode('utf-8', 'replace'))
    print('PARTIAL_SOURCE_SHA256', hashlib.sha256(ptext).hexdigest(), 'BYTES', len(ptext))
    print('TOTAL_SOURCE_SHA256', hashlib.sha256(ttext).hexdigest(), 'BYTES', len(ttext))
    missing = [a for a in PARTIAL_ANCHORS if norm(a) not in pn]
    missing += [a for a in TOTAL_ANCHORS if norm(a) not in tn]
    print('SOURCE_ANCHORS', len(PARTIAL_ANCHORS) + len(TOTAL_ANCHORS),
          'MISSING', len(missing))
    for m in missing:
        print('  MISSING:', m)

    v, e, L, tris, s1, s2 = V.build_partial()
    pspec = {
        'vertices': v,
        'triangles': tris,
        'private': [t[0] for t in tris],
        'terminals': [s1, s2],
        'edges': sorted(e),
        'lists': {str(k): list(x) for k, x in sorted(L.items())},
    }
    idx, edges = V.build_total()
    tspec = {
        'vertices': 20,
        'edges': sorted(edges),
        'cross_lists': {str(k): list(x) for k, x in sorted(V.source_lists()[1].items())},
        'internal_list_rule': '{1,2,3,4,5} \\ {i} on every vertex and edge of Bi',
    }
    for name, spec in (('PARTIAL', pspec), ('TOTAL', tspec)):
        raw = json.dumps(spec, sort_keys=True, separators=(',', ':')).encode()
        print(name, 'CANONICAL_BYTES', len(raw),
              'CANONICAL_SHA256', hashlib.sha256(raw).hexdigest())
    print('BYTE_CHECK', 'PASS' if not missing else 'FAIL')
    return 0 if not missing else 1


if __name__ == '__main__':
    sys.exit(main())
