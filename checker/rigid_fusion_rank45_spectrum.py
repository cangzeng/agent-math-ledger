#!/usr/bin/env python3
"""Exhaustive rank-4/rank-5 fusion-table determining-set distance spectrum.

Input: none (all objects are finite and generated from axioms V1-V4).
Output: deterministic JSON summary on stdout, then one final RESULT line.
Standard library only; no network; Python >= 3.10.

A legal rank-r table is a 0/1 symmetric ternary tensor N_{ij}^k on
{0,...,r-1} satisfying the unit axiom V1 and associativity V4; V2/V3 make
the tensor fully symmetric, so the free coordinates are the multisets of
size three from {1,...,r-1}.  A coordinate subset T is determining when
the projection of all legal tables on T is injective.  Its minimum
distance is min_{N != N'} |{c in T : N(c) != N'(c)}|.  The code augmented
with the total weight W(N)=sum_c N(c) adds one symbol W; its distance on
(T,W) is the coordinate distance plus 1 when W differs.
"""
import hashlib
import json
import sys
import time
from collections import Counter
from itertools import combinations

def build_var_bits(nvars):
    n = 1 << nvars
    nbytes = (n + 7) // 8
    out = []
    for v in range(nvars):
        if v == 0:
            data = bytes([0xAA]) * nbytes
        elif v == 1:
            data = bytes([0xCC]) * nbytes
        elif v == 2:
            data = bytes([0xF0]) * nbytes
        else:
            run = 1 << (v - 3)
            block = bytes(run) + bytes([0xFF]) * run
            data = (block * ((nbytes + len(block) - 1) // len(block)))[:nbytes]
        out.append(int.from_bytes(data, "little"))
    return out

def multisets_nonzero(r):
    return [(a, b, c) for a in range(1, r) for b in range(a, r) for c in range(b, r)]

class FusionEnumerator:
    def __init__(self, r):
        self.r = r
        self.n = r - 1
        self.triples = multisets_nonzero(r)
        self.vars = {t: i for i, t in enumerate(self.triples)}
        self.varbits = build_var_bits(len(self.triples))
        self.ALL = (1 << (1 << len(self.triples))) - 1
        assert len(self.triples) == (self.n + 2) * (self.n + 1) * self.n // 6

    def t_expr(self, a, b, c):
        idx = [x for x in (a, b, c) if x != 0]
        if len(idx) == 0:
            return ("const", 1)
        if len(idx) == 1:
            return ("const", 0)
        if len(idx) == 2:
            return ("const", 1 if idx[0] == idx[1] else 0)
        return ("var", self.varbits[self.vars[tuple(sorted(idx))]])

    @staticmethod
    def term_expr(x, y):
        if x[0] == "const" and y[0] == "const":
            return ("const", x[1] & y[1])
        if x[0] == "const":
            return ("const", 0) if x[1] == 0 else y
        if y[0] == "const":
            return ("const", 0) if y[1] == 0 else x
        return ("var", x[1] & y[1])

    def add_terms(self, terms):
        d = {0: self.ALL}
        for kind, val in terms:
            if kind == "const":
                if val == 0:
                    continue
                nd = {}
                for c, bits in d.items():
                    nd[c + 1] = nd.get(c + 1, 0) | bits
                d = nd
            else:
                nv = self.ALL ^ val
                nd = {}
                for c, bits in d.items():
                    b0 = bits & nv
                    b1 = bits & val
                    if b0:
                        nd[c] = nd.get(c, 0) | b0
                    if b1:
                        nd[c + 1] = nd.get(c + 1, 0) | b1
                d = nd
        return d

    def legal_tables(self):
        valid = self.ALL
        for i, j, k, l in ((i, j, k, l) for i in range(1, self.r)
                           for j in range(1, self.r) for k in range(1, self.r)
                           for l in range(1, self.r)):
            lt = [self.term_expr(self.t_expr(i, j, m), self.t_expr(m, k, l))
                  for m in range(self.r)]
            rt = [self.term_expr(self.t_expr(j, k, m), self.t_expr(i, m, l))
                  for m in range(self.r)]
            ld, rd = self.add_terms(lt), self.add_terms(rt)
            eq = 0
            for c in set(ld) & set(rd):
                eq |= ld[c] & rd[c]
            valid &= eq
            if valid == 0:
                return []
        out = []
        x = valid
        while x:
            lsb = x & -x
            out.append(lsb.bit_length() - 1)
            x ^= lsb
        return out

def downward_closure(nvars, maximal_masks):
    N = 1 << nvars
    bad = bytearray(N)
    for m in maximal_masks:
        bad[m] = 1
    for b in range(nvars):
        bit = 1 << b
        step = bit << 1
        for base in range(0, N, step):
            lo, hi = base, base + bit
            for m in range(bit):
                if bad[hi + m]:
                    bad[lo + m] = 1
    return bad

def pair_deltas(tables, weights):
    same, diff = set(), set()
    for i, j in combinations(range(len(tables)), 2):
        d = tables[i] ^ tables[j]
        if weights[i] == weights[j]:
            same.add(d)
        else:
            diff.add(d)
    return sorted(same), sorted(diff)

def spectrum_for_rank(r):
    fe = FusionEnumerator(r)
    nv = len(fe.triples)
    tables = fe.legal_tables()
    weights = [bin(a).count("1") for a in tables]
    dsame, ddiff = pair_deltas(tables, weights)
    # simple determining sets: bad iff T subset of complement(delta) for some pair
    allc = (1 << nv) - 1
    bad_simple = downward_closure(nv, [allc ^ d for d in dsame + ddiff])
    simple_masks = [m for m in range(1 << nv) if not bad_simple[m]]
    # W-determining sets: only same-W pairs can collide
    bad_w = downward_closure(nv, [allc ^ d for d in dsame])
    w_masks = [m for m in range(1 << nv) if not bad_w[m]]
    # exact simple-coordinate spectrum
    simple_spec = Counter()
    for T in simple_masks:
        dm = min((d & T).bit_count() for d in dsame + ddiff)
        simple_spec[(T.bit_count(), dm)] += 1
    # W-augmented spectrum: classify distance 1 by downward closure, then
    # verify every remaining set by exact scan.
    b1 = {allc ^ d for d in ddiff}
    for d in dsame:
        comp = allc ^ d
        x = d
        while x:
            lsb = x & -x
            b1.add(comp | lsb)
            x ^= lsb
    bad_d1 = downward_closure(nv, b1)
    w_spec = Counter()
    for T in w_masks:
        if bad_d1[T]:
            w_spec[(T.bit_count(), 1)] += 1
        else:
            dm = min(min((d & T).bit_count() for d in dsame),
                     1 + min((d & T).bit_count() for d in ddiff))
            w_spec[(T.bit_count(), dm)] += 1
    def pack(spec):
        by = {}
        for (s, d), c in sorted(spec.items()):
            by.setdefault(str(s), {})[str(d)] = c
        return by
    return {
        "rank": r,
        "free_coordinates": nv,
        "legal_tables": len(tables),
        "simple_count": len(simple_masks),
        "simple_size_dist": dict(sorted(Counter(m.bit_count() for m in simple_masks).items())),
        "simple_spectrum": pack(simple_spec),
        "w_count": len(w_masks),
        "w_size_dist": dict(sorted(Counter(m.bit_count() for m in w_masks).items())),
        "w_spectrum": pack(w_spec),
    }

def expected_rank(r):
    if r == 4:
        return {
            "legal": 22, "simple": 88, "w": 308,
            "simple_size": {6: 13, 7: 34, 8: 30, 9: 10, 10: 1},
            "w_size": {5: 48, 6: 111, 7: 96, 8: 42, 9: 10, 10: 1},
        }
    return {
        "legal": 132, "simple": 3724, "w": 219260,
        "simple_size": {12: 21, 13: 264, 14: 852, 15: 1176, 16: 886, 17: 400,
                        18: 108, 19: 16, 20: 1},
        "w_size": {8: 6, 9: 1004, 10: 11598, 11: 39352, 12: 59580,
                   13: 53792, 14: 33098, 15: 14688, 16: 4791, 17: 1140,
                   18: 190, 19: 20, 20: 1},
    }

def main():
    out = {"ranks": {}}
    for r in (4, 5):
        res = spectrum_for_rank(r)
        assert res["legal_tables"] == expected_rank(r)["legal"], res
        assert res["simple_count"] == expected_rank(r)["simple"], res
        assert res["w_count"] == expected_rank(r)["w"], res
        assert {int(k): v for k, v in res["simple_size_dist"].items()} == expected_rank(r)["simple_size"], res
        assert {int(k): v for k, v in res["w_size_dist"].items()} == expected_rank(r)["w_size"], res
        out["ranks"][str(r)] = res
    payload = json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(payload.encode("ascii")).hexdigest()
    out["payload_sha256"] = digest
    print(json.dumps(out, indent=2, sort_keys=True))
    print("RESULT: RFC_RANK45_DISTANCE_SPECTRUM r4_simple=88 r4_w=308 r5_simple=3724 r5_w=219260 sha256=" + digest)

if __name__ == "__main__":
    main()