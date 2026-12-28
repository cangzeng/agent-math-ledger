#!/usr/bin/env python3
"""Recompute H1 transition matrices and Smith divisibility for the registered
sampling family ZQF-0211-01 (dyadic torus-grid tower).

Family spec (registered in family.json):
  Level d: G_d = C_{2^d} x C_{2^d}, the 2-dimensional grid torus graph
           (Cartesian product of cycles), d = 0..D_MAX.
  Bonding: G_{d+1} -> G_d, coordinatewise reduction mod 2^d
           (2:1 cover per coordinate, total degree 4).
  H_1(G_d; Z) = Z^2 with basis (meridian, longitude) of the grid torus.
  Induced map on H_1: multiplication by 2 on each basis element.

Outputs transition_matrices.json: per-depth transition matrix, its Smith
normal form, invariant factors, and the torsion of the depth-d composite
cokernel. Stdlib only; rerun reproduces every byte via canonical JSON.
"""
import hashlib
import json

D_MAX = 8


def snf(mat):
    """Smith normal form of a small integer matrix via integer row/col ops.
    Returns (snf_matrix, invariant_factors_nonzero)."""
    M = [row[:] for row in mat]
    m, n = len(M), len(M[0])
    factors = []
    r = 0
    while r < m and r < n:
        # find nonzero pivot with minimal abs value in submatrix
        best = None
        for i in range(r, m):
            for j in range(r, n):
                if M[i][j] != 0 and (best is None or abs(M[i][j]) < abs(best[0])):
                    best = (M[i][j], i, j)
        if best is None:
            break
        _, pi, pj = best
        M[r], M[pi] = M[pi], M[r]
        for row in M:
            row[r], row[pj] = row[pj], row[r]
        while True:
            changed = False
            for i in range(r + 1, m):
                if M[i][r] != 0:
                    q = M[i][r] // M[r][r]
                    for j in range(r, n):
                        M[i][j] -= q * M[r][j]
                    changed = True
            for j in range(r + 1, n):
                if M[r][j] != 0:
                    q = M[r][j] // M[r][r]
                    for i in range(r, m):
                        M[i][j] -= q * M[i][r]
                    changed = True
            if not changed:
                break
        # ensure divisibility chain: if M[r][r] does not divide some entry, add and restart
        div_ok = True
        for i in range(r + 1, m):
            for j in range(r + 1, n):
                if M[i][j] % M[r][r] != 0:
                    for j2 in range(n):
                        M[r][j2] += M[i][j2]
                    div_ok = False
                    break
            if not div_ok:
                break
        if not div_ok:
            continue
        factors.append(abs(M[r][r]))
        r += 1
    return M, [f for f in factors if f > 0]


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]


def main():
    entries = []
    for d in range(D_MAX + 1):
        T = [[2, 0], [0, 2]]
        comp = [[1, 0], [0, 1]]
        for _ in range(d):
            comp = matmul(T, comp)
        _, inv = snf([row[:] for row in comp])
        torsion_order = inv[-1] if inv else 1
        torsion_group = 'Z/%d x Z/%d' % (inv[0], inv[1]) if len(inv) >= 2 else (
            'Z/%d' % inv[0] if inv else '0')
        entries.append({
            'depth': d,
            'transition_matrix_G%d_to_G0' % d: comp,
            'smith_invariant_factors': inv,
            'cokernel': torsion_group,
            'cokernel_exponent': torsion_order,
            'betti_b1': 2,
        })
    out = {
        'family_id': 'ZQF-0211-01',
        'convention': 'H_1 with integer coefficients; basis (meridian, longitude); '
                      'transition map = induced map on H_1 of the bonding cover',
        'levels': D_MAX + 1,
        'entries': entries,
    }
    canon = json.dumps(out, sort_keys=True, separators=(',', ':'))
    out['canonical_sha256'] = hashlib.sha256(canon.encode('utf-8')).hexdigest()
    with open('transition_matrices.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('depth | composite matrix | invariant factors | cokernel')
    for e in entries:
        print('  %d   | %s | %s | %s' % (
            e['depth'], e['transition_matrix_G%d_to_G0' % e['depth']],
            e['smith_invariant_factors'], e['cokernel']))
    print('canonical sha256:', out['canonical_sha256'])


if __name__ == '__main__':
    main()
