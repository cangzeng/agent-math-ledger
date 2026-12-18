#!/usr/bin/env python3
"""ROW-2026-0257: structural sufficient conditions for subset-sum separation beyond box counting.

Theorem A (projection certificate): if there exists w in Z^d such that the scalar
projections b_i = w.a_i (after a fixed order) are positive and superincreasing
(b_1>0 and b_k > b_1+...+b_{k-1} for k>=2), then the vector family is subset-sum
separated. More generally, any w for which the scalar subset sums are pairwise
distinct certifies vector separation.

Theorem A' (mod-p certificate): if {a_i mod p} are linearly independent over F_p,
then the family is subset-sum separated over Z (special case of the projection/test:
nonzero binary combination gives zero mod p; rank test is polynomial time).

Theorem B (simplex refinement for nonnegative bounded-total-weight vectors):
if a_i in Z_{>=0}^d and sum_j a_{ij} <= S, then every subset sum lies in the
integer simplex {x>=0: sum x_j <= m S}, which has C(mS+d,d) points, giving
2^m <= C(mS+d,d) instead of the box (mB+1)^d.
"""
import sys, itertools, math
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")

def dot(w, v):
    return sum(w[i]*v[i] for i in range(len(v)))

def is_separated(fam, check_unique=True):
    sums = set()
    m = len(fam)
    for mask in range(1 << m):
        s = tuple(sum(fam[i][k] for i in range(m) if (mask >> i) & 1) for k in range(len(fam[0])))
        if s in sums:
            return False
        sums.add(s)
    return True

def superincreasing_ok(vals):
    vals = list(vals)
    if not vals or vals[0] <= 0:
        return False
    s = vals[0]
    for b in vals[1:]:
        if b <= s:
            return False
        s += b
    return True

def gf2_rank(vecs):
    # vectors are lists of ints; reduce mod 2, Gaussian elimination
    rows = [[x & 1 for x in v] for v in vecs]
    rank = 0
    ncols = len(rows[0]) if rows else 0
    for c in range(ncols):
        piv = None
        for r in range(rank, len(rows)):
            if rows[r][c]:
                piv = r; break
        if piv is None:
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        for r in range(len(rows)):
            if r != rank and rows[r][c]:
                rows[r] = [rows[r][j] ^ rows[rank][j] for j in range(ncols)]
        rank += 1
    return rank

def box_max_m(d, B, limit=200):
    best = 0
    for m in range(0, limit+1):
        if (1 << m) <= (2*m*B + 1)**d:
            best = m
        else:
            break
    return best

# Explicit example where the box count is strictly weaker:
# d=2, B=1, m=2: box count 2^2=4 <= (5)^2=25 holds for BOTH
#   A = {(1,0),(0,1)} (separated) and B = {(1,0),(1,0)} (not separated).
A = [(1,0),(0,1)]
Bfam = [(1,0),(1,0)]
assert is_separated(A) and not is_separated(Bfam)
# mod-2 rank certificate separates A from Bfam
assert gf2_rank(A) == 2 and gf2_rank(Bfam) == 1
# projection w=(2,1) values 2,1 have distinct subset sums (not superincreasing after sort 1,2? 2>1 true -> superincreasing)
vals = sorted(dot((2,1), v) for v in A)
assert vals == [1,2] and superincreasing_ok(vals)
print("EX1_BOX_WEAKER d=2 B=1 m=2 box_condition=True A_sep=True B_sep=False mod2_rank_A=2 mod2_rank_B=1 exp_values=%s"%vals)
print("BOX_MAX_D2_B1=%d MOD2_RANK_LIMIT=2" % box_max_m(2,1))

# Example beyond rank-d: d=2, B=2, superincreasing projection w=(4,1), m=3 > d=2
Cfam = [(1,0),(0,1),(1,2)]
w = (4,1)
vals = [dot(w,v) for v in Cfam]  # 4,1,6 -> order (0,1): 1,4,6 is superincreasing
ordered = sorted(vals)
assert ordered == [1,4,6] and superincreasing_ok(ordered)
assert is_separated(Cfam)
print("EX2_PROJECTION_BEYOND_RANK d=2 B=2 m=3 w=(4,1) values=%s sorted=%s superincreasing=True separated=True" % (vals, ordered))
print("BOX_MAX_D2_B2=%d (box allows much more; projection certificate is sufficient not necessary)" % box_max_m(2,2))

# Theorem B simplex refinement checks
# d=2,S=1: 2^m <= C(m+2,2); largest m is 3 vs box max 5
for d,S in [(2,1),(3,1)]:
    boxB = S  # box with B=S
    mb = box_max_m(d, boxB)
    ms = 0
    for m in range(0, 100):
        if (1 << m) <= math.comb(m*S + d, d):
            ms = m
        else:
            break
    # fair nonnegative coordinate box [0,m]^d: 2^m <= (m+1)^d
    mn = 0
    for m in range(0, 100):
        if (1 << m) <= (m + 1) ** d:
            mn = m
        else:
            break
    assert ms < mn <= mb, (d,S,ms,mn,mb)
    print("SIMPLEX d=%d S=%d simplex_max=%d nonneg_box_max=%d general_box_max=%d IMPROVES=YES" % (d,S,ms,mn,mb))

print("SEPARATION_DEFINITION_CHECKS=OK")
print("RESULT: STRUCTURAL_SUFFICIENT_CONDITION_BEYOND_BOX")