"""Verifier for ROW-2026-0024: an enumeration claim about the three-dot torus ledger.

The candidate is an enumeration claim: it asserts, for one torus size N, the constraint
rank, the solution-space dimension, how many of the seven binary coordinates a = 1..7
reach rank 2, and where the ternary functional vanishes. The verifier rebuilds the
constraint matrix from the rule the volume states (x_ij + x_{i+1,j} + x_{i,j+1} = 0 on
Z_N x Z_N over GF(2)), eliminates over GF(2), and compares every asserted number.

A candidate whose numbers do not reproduce is REFUTES: the enumeration claim is wrong.
"""


def idx(i, j, n):
    return (i % n) * n + (j % n)


def basis_of(rows):
    basis = {}
    for r in rows:
        cur = r
        while cur:
            p = cur.bit_length() - 1
            if p in basis:
                cur ^= basis[p]
            else:
                basis[p] = cur
                break
    return basis


def in_span(basis, vec):
    cur = vec
    while cur:
        p = cur.bit_length() - 1
        if p not in basis:
            return False
        cur ^= basis[p]
    return True


def recompute(n):
    rows = []
    for i in range(n):
        for j in range(n):
            m = (1 << idx(i, j, n)) | (1 << idx(i + 1, j, n)) | (1 << idx(i, j + 1, n))
            rows.append(m)
    basis = basis_of(rows)
    rank = len(basis)
    dim = n * n - rank

    def point(a, b):
        return 1 << idx(a, b, n)

    binary = 0
    for a in range(1, 8):
        p1, p2 = point(0, 0), point(a, 0)
        if not (in_span(basis, p1) or in_span(basis, p2) or in_span(basis, p1 ^ p2)):
            binary += 1

    vanish = [a for a in range(1, min(n, 8))
              if in_span(basis, point(0, 0) ^ point(a, 0) ^ point(0, a))]
    return {"N": n, "rank": rank, "dim": dim, "binary_rank2": binary, "ternary_vanish": vanish}


def verify(cand):
    n = cand.get("N")
    if not isinstance(n, int) or n < 3:
        return {"verdict": "REFUTES", "detail": "candidate does not name a torus size N"}
    got = recompute(n)
    checks = [
        ("rank", cand.get("asserted_rank")),
        ("dim", cand.get("asserted_dim")),
        ("binary_rank2", cand.get("asserted_binary_rank2")),
        ("ternary_vanish", cand.get("asserted_ternary_vanish")),
    ]
    for key, asserted in checks:
        if asserted is None:
            return {"verdict": "REFUTES", "detail": "candidate omits asserted_%s" % key}
        if asserted != got[key]:
            return {"verdict": "REFUTES",
                    "detail": "%s: asserted %s, recomputed %s at N=%d"
                              % (key, asserted, got[key], n)}
    return {"verdict": "RECEIPT_OK",
            "detail": "rank=%d dim=%d binary_rank2=%d ternary_vanish=%s at N=%d"
                      % (got["rank"], got["dim"], got["binary_rank2"],
                         got["ternary_vanish"], n)}
