"""Pair features, split into a cheap pass and a costly pass so most pairs skip the costly one."""
import math
from collections import Counter
from difflib import SequenceMatcher

NAMES = [
    "name_keys", "core_eq", "tok_frac", "first_eq", "nameless",
    "legal_eq", "legal_diff", "juris_eq", "juris_diff", "city_eq", "city_diff",
    "date_full", "date_year", "date_diff", "addr_eq", "addr_diff",
    "ref_eq", "ref_diff", "other_keys", "ambig", "len_gap",
    "fuzzy_all", "compact_ratio", "renamed_doc", "renamed_place",
]


def fuzzy_hits(ta, tb):
    """Count tokens of the shorter core that match a token of the other within one edit."""
    if len(ta) > len(tb):
        ta, tb = tb, ta
    hits = 0
    for da in ta:
        for db in tb:
            if not da.isdisjoint(db):
                hits += 1
                break
    return hits


class Featurizer:
    def __init__(self, A, B, name_key_count):
        self.A, self.B = A, B
        self.nkc = name_key_count  # record -> number of name keys it emits
        both = Counter(r.compact for r in B if r.compact)
        both.update(r.compact for r in A if r.compact)
        self.freq = both

    def cheap(self, ai, bi, n, o):
        """Fill every feature except the costly name comparisons (2, 3, 21 to 24)."""
        a, b = self.A[ai], self.B[bi]
        f = [0.0] * len(NAMES)
        if a.core and b.core:
            f[0] = n / max(1, min(self.nkc(a), self.nkc(b)))
            f[1] = 1.0 if a.compact == b.compact else 0.0
            f[19] = math.log(self.freq[a.compact] + self.freq[b.compact])
            f[20] = abs(len(a.core) - len(b.core))
        else:
            f[4] = 1.0
        if a.legal and b.legal:
            if a.legal == b.legal:
                f[5] = 1.0
            else:
                f[6] = 1.0
        if a.juris and b.juris:
            f[7 if a.juris == b.juris else 8] = 1.0
        if a.city and b.city:
            f[9 if a.city == b.city else 10] = 1.0
        if a.date and b.date:
            if a.date[0] != b.date[0]:
                f[13] = 1.0
            elif a.date[1] and b.date[1]:
                if a.date[1] & b.date[1]:
                    f[11] = 1.0
                else:
                    f[13] = 1.0
            else:
                f[12] = 1.0
        if a.addr and b.addr:
            f[14 if a.addr == b.addr else 15] = 1.0
        if a.ref and b.ref:
            f[16 if a.ref == b.ref else 17] = 1.0
        f[18] = min(o, 3)
        return f

    @staticmethod
    def upper_bound(w, f):
        """Largest amount the costly features could still add to the score."""
        ub = 0.0
        if not f[4]:
            ub += max(0.0, w[2]) + max(0.0, w[3]) + max(0.0, w[21]) + max(0.0, w[22])
        ub += max(0.0, w[23] * (f[11] + f[14] + f[16])) + max(0.0, w[24] * (f[7] + f[9]))
        return ub

    def finish(self, f, ai, bi, n):
        """Fill the costly features in place.

        A missing name counts as 'names differ', so the renamed company
        features apply to it too.
        """
        if f[4]:
            f[23] = f[11] + f[14] + f[16]
            f[24] = f[7] + f[9]
            return f
        a, b = self.A[ai], self.B[bi]
        f[2] = fuzzy_hits(a.dels, b.dels) / min(len(a.core), len(b.core))
        f[3] = 0.0 if a.dels[0].isdisjoint(b.dels[0]) else 1.0
        if f[2] == 1.0 and f[20] == 0:
            f[21] = 1.0
        if f[1]:
            f[22] = 1.0
        elif n:
            f[22] = SequenceMatcher(None, a.compact, b.compact, autojunk=False).ratio()
        if f[2] < 0.5:  # names mostly differ: a renamed company needs other proof
            f[23] = f[11] + f[14] + f[16]
            f[24] = f[7] + f[9]
        return f

    def __call__(self, ai, bi, n, o):
        return self.finish(self.cheap(ai, bi, n, o), ai, bi, n)
