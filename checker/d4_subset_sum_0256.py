#!/usr/bin/env python3
"""Exhaustive determination of the maximum subset-sum-separated family in {-1,0,1}^4 minus {0}.

ROW-2026-0256 / A1-artifact.
A family a_1,...,a_m is subset-sum separated iff the 2^m subset sums are
pairwise distinct, equivalently iff there is no nonzero c in {-1,0,1}^m with
sum c_i a_i = 0.

Symmetry reduction: replacing a_i by -a_i preserves separation (it flips the
sign of coefficient c_i in a {-1,0,1}-relation), so every vector is replaced
by the canonical representative of {v,-v} whose first nonzero coordinate is +1.
Also v and -v cannot both belong to a separated family since v+(-v)=0 is a
nontrivial relation. Thus the 80 nonzero vectors reduce to 40 canonical vectors.

Exhaustive depth-first search over the 40 canonical vectors, maintaining the
set of subset sums. A candidate w can be appended to a family with subset-sum
set S exactly when (S+w) intersect S is empty. Branches are pruned only when
even adding every remaining candidate cannot beat the incumbent best.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(newline="\n")
import itertools

D = 4
B = 1

def canonical(v):
    for x in v:
        if x != 0:
            return tuple(-y for y in v) if x < 0 else tuple(v)
    return None

vecs = sorted({canonical(v) for v in itertools.product((-B, 0, B), repeat=D)} - {None})
assert len(vecs) == 40, len(vecs)
assert vecs == sorted(set(vecs))

zero = (0,) * D
best = []
best_nodes = 0

def dfs(cur, sums_list, sums_set, cand, depth):
    global best, best_nodes
    best_nodes += 1
    if depth > len(best):
        best = cur[:]
    if depth + len(cand) <= len(best):
        return
    for pos, i in enumerate(cand):
        if depth + (len(cand) - pos) <= len(best):
            break
        v = vecs[i]
        shifted = [(s[0] + v[0], s[1] + v[1], s[2] + v[2], s[3] + v[3]) for s in sums_list]
        new_set = sums_set.union(shifted)
        new_list = sums_list + shifted
        newcand = []
        for j in cand[pos + 1:]:
            w = vecs[j]
            ok = True
            for s in new_list:
                if (s[0] + w[0], s[1] + w[1], s[2] + w[2], s[3] + w[3]) in new_set:
                    ok = False
                    break
            if ok:
                newcand.append(j)
        dfs(cur + [i], new_list, new_set, newcand, depth + 1)

dfs([], [zero], {zero}, list(range(len(vecs))), 0)
sol = [vecs[i] for i in best]

# Independent check of the found family from scratch.
def is_separated(fam):
    sums = set()
    m = len(fam)
    for mask in range(1 << m):
        s = [0] * D
        for i in range(m):
            if (mask >> i) & 1:
                for k in range(D):
                    s[k] += fam[i][k]
        t = tuple(s)
        if t in sums:
            return False
        sums.add(t)
    return True

assert len(sol) == 8, len(sol)
assert is_separated(sol)

# Show that no family of size 9 exists in canonical space (the exhaustive search
# already established best=8); print a machine-checkable summary.
print("MODEL=subset_sum_separation d=4 B=1 vectors=80 canonical=40")
print("SYMMETRY=sign_flip_invariant_and_at_most_one_of_v_minus_v")
print("SEARCH=exhaustive_depth_first_over_all_canonical_subsets")
print("NODES=%d" % best_nodes)
print("MAX_M=%d" % len(best))
print("MAX_EXACT=8")
for i, v in enumerate(sol):
    print("V%d=%s" % (i, v))
print("SEPARATED_CHECK=%s" % ("YES" if is_separated(sol) else "NO"))
print("SUBSET_SUMS=%d" % (1 << len(sol)))
print("RESULT: D4_B1_MAX_SUBSET_SUM_SEPARATED=8")