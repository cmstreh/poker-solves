"""Strategically distinct flops, ported from GTOpen crates/solver/src/cards.rs
(canonical_flops / canonical_flops_subset). Card = rank*4+suit, ranks 2..A = 0..12, suits c,d,h,s = 0..3.
Usage: flops.py N  -> prints "board weight" lines (N=0 or >=1755: all flops with iso weights)."""
import sys
from itertools import permutations

RANKS, SUITS = "23456789TJQKA", "cdhs"


def name(c):
    return RANKS[c >> 2] + SUITS[c & 3]


def canonical_flops():
    perms = list(permutations(range(4)))
    classes = {}
    for x in range(52):
        for y in range(x):
            for z in range(y):
                best = None
                for p in perms:
                    t = sorted(((c >> 2) << 2 | p[c & 3] for c in (x, y, z)), reverse=True)
                    if best is None or t < best:
                        best = t
                k = tuple(best)
                classes[k] = classes.get(k, 0) + 1
    return [("".join(name(c) for c in k), w) for k, w in sorted(classes.items(), reverse=True)]


def subset(n):
    allf = canonical_flops()
    if n == 0 or n >= len(allf):
        return allf
    total = float(sum(w for _, w in allf))
    out, cum, ti = [], 0.0, 0
    for b, w in allf:
        cum += w
        mult = 0
        while ti < n and ((ti + 0.5) / n) * total <= cum:
            mult += 1
            ti += 1
        if mult:
            out.append((b, mult))
    return out


if __name__ == "__main__":
    for b, w in subset(int(sys.argv[1]) if len(sys.argv) > 1 else 184):
        print(b, w)
