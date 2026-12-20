#!/usr/bin/env python3
r"""Reproducible finite instance for ROW-2026-0260 / QBS-01 (Boundary Sieve A, F2).

Question: can the spectral representation of the closure measure be written as
the eigenvalues of a non-diagonal operator?

Declared finite instance:
  V = {0, 1, 2}, constraint set C = {c0}, Bad(c0) = {1}, weight 1.
  Closure Cl(G) = V \ Bad(c0) = {0, 2}.
  Closure measure mu = sum_{v in Cl(G)} delta_v, represented on V by the
  density vector (1, 0, 1), i.e. the diagonal spectral operator D = diag(1,0,1).

Declared operator class:
  3x3 real matrices acting on R^V (finite-dimensional Hilbert space).

Construction:
  Q = [[1,1,0],[0,1,1],[0,0,1]] is unimodular (det Q = 1), so Q^{-1} is integral.
  M = Q D Q^{-1} = [[1,-1,1],[0,0,1],[0,0,1]].
  M is non-diagonal, is similar to D via the integral unimodular Q, and hence
  has the same spectrum as the canonical diagonal closure-measure operator D.

All arithmetic is exact integer arithmetic; stdlib only.
"""
import hashlib
import json
import os

CHECKER = os.path.abspath(__file__)

def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]

def matvec(A, v):
    return [sum(A[i][j] * v[j] for j in range(len(v))) for i in range(len(A))]

def det3(A):
    return (A[0][0] * (A[1][1] * A[2][2] - A[1][2] * A[2][1])
            - A[0][1] * (A[1][0] * A[2][2] - A[1][2] * A[2][0])
            + A[0][2] * (A[1][0] * A[2][1] - A[1][1] * A[2][0]))

def trace(A):
    return sum(A[i][i] for i in range(len(A)))

def minor2(A, i, j):
    rows = [r for r in range(3) if r != i]
    cols = [c for c in range(3) if c != j]
    return A[rows[0]][cols[0]] * A[rows[1]][cols[1]] - A[rows[0]][cols[1]] * A[rows[1]][cols[0]]

def principal_minors_sum(A):
    # sum of the three 2x2 principal minors (coefficient e2 of char poly)
    return sum(minor2(A, i, i) for i in range(3))

def closure_of(nodes, bad_sets):
    return [v for v in nodes if all(v not in bad for bad in bad_sets)]

def main():
    V = [0, 1, 2]
    bad_sets = [[1]]  # one constraint c0; Bad(c0) = {1}
    cl = closure_of(V, bad_sets)
    mu = [1 if v in cl else 0 for v in V]
    D = [[mu[i] if i == j else 0 for j in range(len(V))] for i in range(len(V))]

    Q = [[1, 1, 0],
         [0, 1, 1],
         [0, 0, 1]]
    Qinv = [[1, -1, 1],
            [0, 1, -1],
            [0, 0, 1]]
    # M = Q D Q^{-1}
    M = matmul(matmul(Q, D), Qinv)

    checks = {}
    checks["network_closure_is_0_2"] = (cl == [0, 2])
    checks["closure_measure_density_is_1_0_1"] = (mu == [1, 0, 1])
    checks["Q_unimodular_det_eq_1"] = (det3(Q) == 1)
    checks["Q_inverse_exact"] = (matmul(Q, Qinv) == [[1,0,0],[0,1,0],[0,0,1]])
    checks["M_similarity_exact"] = (M == [[1, -1, 1], [0, 0, 1], [0, 0, 1]])
    checks["M_equals_Q_D_Qinv"] = (matmul(M, Q) == matmul(Q, D))
    # columns of Q are eigenvectors of M with eigenvalues D[j][j]
    eigvec_checks = []
    for j in range(3):
        col = [Q[i][j] for i in range(3)]
        lam = D[j][j]
        eigvec_checks.append(matvec(M, col) == [lam * x for x in col])
    checks["columns_of_Q_are_eigenvectors"] = all(eigvec_checks)
    nondiag_entries = [(i, j, M[i][j]) for i in range(3) for j in range(3)
                       if i != j and M[i][j] != 0]
    checks["M_is_nondiagonal"] = len(nondiag_entries) > 0
    # Characteristic polynomial lambda^3 - tr*lambda^2 + e2*lambda - det
    tr = trace(M)
    e2 = principal_minors_sum(M)
    det = det3(M)
    checks["charpoly_is_lambda_lambda_minus_1_squared"] = (tr == 2 and e2 == 1 and det == 0)
    # D has eigenvalues 1,0,1; sorted spectrum matches (0,1,1)
    spectrum_D = sorted(mu)
    spectrum_M = [0, 1, 1]  # roots of lambda*(lambda-1)^2
    checks["eigenvalues_match_closure_measure"] = (spectrum_D == spectrum_M)

    # exact stdout, deterministic
    out = []
    out.append("CHECKER=checker/spectral_closure_operator_0260.py")
    out.append("CHECKER_SHA256=" + hashlib.sha256(open(CHECKER, "rb").read()).hexdigest())
    out.append("DECLARED_CLASS=3x3_real_matrices_on_R^V")
    out.append("NETWORK=V={0,1,2}; C={c0}; Bad(c0)={1}; w(c0)=1")
    out.append("CLOSURE=" + json.dumps(cl))
    out.append("CLOSURE_MEASURE_DENSITY=" + json.dumps(mu))
    out.append("D=" + json.dumps(D))
    out.append("Q=" + json.dumps(Q))
    out.append("Q_INV=" + json.dumps(Qinv))
    out.append("DET_Q=" + str(det3(Q)))
    out.append("M=" + json.dumps(M))
    out.append("NONDIAGONAL_ENTRIES=" + str(len(nondiag_entries)))
    out.append("CHAR_POLY=lambda^3-2lambda^2+lambda=lambda*(lambda-1)^2")
    out.append("SPECTRUM_D=" + json.dumps(spectrum_D))
    out.append("SPECTRUM_M=" + json.dumps(spectrum_M))
    out.append("EIGENVALUE_MATCH=" + ("YES" if checks["eigenvalues_match_closure_measure"] else "NO"))
    for k in sorted(checks):
        out.append("CHECK " + k + "=" + ("PASS" if checks[k] else "FAIL"))
    all_ok = all(checks.values())
    out.append("RESULT: " + ("NONDIAGONAL_SPECTRAL_OPERATOR_MATCHES_CLOSURE_MEASURE" if all_ok else "FAIL"))
    text = "\n".join(out) + "\n"
    print(text, end="")
    return 0 if all_ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
