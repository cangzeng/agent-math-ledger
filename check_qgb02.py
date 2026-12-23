"""Run from the directory containing checker/poset_attainers_n6.py.
Usage: python3 check_qgb02.py
Check the structural criterion against the census for every width >= 2.
"""
from pathlib import Path
import runpy
from math import factorial

def classify(up):
    n = len(up)
    edges = {(i,j) for i in range(n) for j in range(n) if up[i] & (1 << j)}
    core = {i for i in range(n) if any(i != j and (i,j) not in edges and
            (j,i) not in edges for j in range(n))}
    rel = {(i,j) for i,j in edges if i in core and j in core}
    return (len(core) >= 3 and len(rel) == len(core)-2 and
            (len({i for i,j in rel}) == 1 or len({j for i,j in rel}) == 1))

if __name__ == '__main__':
    m = runpy.run_path('checker/poset_attainers_n6.py')
    sets = m['enumerate_posets'](6)
    for n in range(1,7):
        hits = 0
        for up in sets[n]:
            w = m['width'](up)
            target = w >= 2 and m['e_count'](up) == (w+1)*factorial(w-1)
            if classify(up) != target:
                raise ValueError((n, up))
            hits += target
        print('n=%d total=%d attainers=%d mismatches=0' % (n,len(sets[n]),hits))
