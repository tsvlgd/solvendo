"""Candidate pair generation.

Comparing every A row with every B row is 2.5 billion pairs, far too slow.
Each record emits a few keys; two records become candidates when they share
a key. Keys are chosen so a true pair shares at least one even with a typo.
The number of shared keys is kept as a cheap similarity signal.
"""
from collections import defaultdict
from functools import lru_cache

MAX_BLOCK = 60  # keys shared by more B rows than this carry no identity


@lru_cache(maxsize=None)
def _name_keys(core, dels):
    """Pairs of core tokens, one side allowed one edit (via deletion variants)."""
    keys = set()
    n = len(core)
    for i in range(n):
        for j in range(n):
            if i != j:
                for d in dels[i]:
                    keys.add(("p", d, core[j]))
    if n == 1:
        keys.update(("s", d) for d in dels[0])
    if core:
        keys.add(("c", "".join(core)))  # catches broken spacing: 'CoMinerals'
    return frozenset(keys)


def keys_of(r):
    name = _name_keys(r.core, r.dels)
    other = set()
    if r.ref:
        other.add(("r", r.ref))
    if r.addr:
        other.add(("a", r.addr))
    if r.date and r.date[1]:
        for md in r.date[1]:
            other.add(("d", r.date[0], md))
    if r.core and r.city:
        other.add(("f", r.core[0], r.city))  # truncated names keep their first word
    return name, other


def candidates(A, B, top_k=None):
    """Yield (a_index, b_index, shared name keys, shared other keys).

    With top_k, keep only the best scoring B rows for each A row
    (score = name keys + 6 * other keys). This bounds the work done later.
    """
    from collections import Counter
    index = defaultdict(list)
    for bi, r in enumerate(B):
        name, other = keys_of(r)
        for k in name:
            index[k].append(bi)
        for k in other:
            index[("o",) + k].append(bi)
    for ai, r in enumerate(A):
        name, other = keys_of(r)
        cn, co = Counter(), Counter()
        for k in name:
            hits = index.get(k)
            if hits and len(hits) <= MAX_BLOCK:
                cn.update(hits)
        for k in other:
            hits = index.get(("o",) + k)
            if hits and len(hits) <= MAX_BLOCK:
                co.update(hits)
        if not cn and not co:
            continue
        cand = set(cn) | set(co)
        if top_k and len(cand) > top_k:
            cand = sorted(cand, key=lambda b: -(min(cn[b], 12) + 6 * co[b]))[:top_k]
        for bi in cand:
            yield ai, bi, cn[bi], co[bi]
