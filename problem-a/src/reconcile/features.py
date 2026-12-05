"""Pair features, split into a cheap pass and a costly pass so most pairs skip the costly one."""
import math
from collections import Counter
from difflib import SequenceMatcher

NAMES = [
    "name_keys", "core_eq", "tok_frac", "first_eq", "nameless",
    "legal_eq", "legal_diff", "juris_eq", "juris_diff", "city_eq", "city_diff",
    "date_full", "date_year", "date_diff", "addr_eq", "addr_diff",
    "ref_eq", "ref_diff", "other_keys", "ambig", "len_gap",
    "fuzzy_all", "compact_ratio", "renamed_doc", "renamed_place", "trunc", "near_miss",
]


def truncated(a, b):
    """True when one name looks like the other cut short ('Solzon Glob')."""
    x, y = a.rawc, b.rawc
    if len(x) > len(y):
        x, y = y, x
    if len(x) >= 5 and len(y) > len(x) and y.startswith(x):
        return True
    x, y = a.compact, b.compact
    if len(x) > len(y):
        x, y = y, x
    return len(x) >= 5 and len(y) > len(x) and y.startswith(x)


def fuzzy_hits(a, b, tokfreq):
    """Compare core tokens of the shorter name against the longer one.

    Returns (hits, near): hits counts tokens equal or within one edit;
    near counts the hits that are within one edit but where both spellings
    are common words in the files, which means two different names
    ('Hiraara' and 'Niraara'), not a typo.
    """
    if len(a.core) > len(b.core):
        a, b = b, a
    hits = near = 0
    bc, bd = b.core, b.dels
    for i, t in enumerate(a.core):
        if t in bc:
            hits += 1
            continue
        da = a.dels[i]
        for j, db in enumerate(bd):
            if not da.isdisjoint(db):
                hits += 1
                if tokfreq[t] >= 5 and tokfreq[bc[j]] >= 5:
                    near += 1
                break
    return hits, near


class Featurizer:
    def __init__(self, A, B, name_key_count):
        self.A, self.B = A, B
        self.nkc = name_key_count  # record -> number of name keys it emits
        both = Counter(r.compact for r in B if r.compact)
        both.update(r.compact for r in A if r.compact)
        self.freq = both
        self.tokfreq = Counter(t for recs in (A, B) for r in recs for t in set(r.core))

    def cheap(self, ai, bi, n, o):
        """Fill every feature except the costly name comparisons (2, 3, 21 to 24)."""
        a, b = self.A[ai], self.B[bi]
        f = [0.0] * len(NAMES)
        if a.core and b.core:
            f[0] = n / max(1, min(self.nkc(a), self.nkc(b)))
            f[1] = 1.0 if a.compact == b.compact else 0.0
            f[19] = math.log(self.freq[a.compact] + self.freq[b.compact])
            f[20] = abs(len(a.core) - len(b.core))
            if not f[1] and truncated(a, b):
                f[25] = 1.0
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
            ub += max(0.0, w[2]) + max(0.0, w[3]) + max(0.0, w[21]) + max(0.0, w[22]) + 3 * max(0.0, w[26])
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
        hits, near = fuzzy_hits(a, b, self.tokfreq)
        f[2] = hits / min(len(a.core), len(b.core))
        f[26] = min(near, 3)  # capped so the gate's bound of 3 * weight is always safe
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


def make_gate(feat, w):
    """Return gate(ai, bi, n, o) -> optimistic logit, equal to
    logit(cheap features) + upper_bound, without building a feature list.

    Used to drop most pairs before any allocation. Must stay in step with
    Featurizer.cheap and Featurizer.upper_bound; tests/test_reconcile.py checks it.
    """
    A, B, nkc, freq = feat.A, feat.B, feat.nkc, feat.freq
    log = math.log
    (w0, w1, _, _, w4, w5, w6, w7, w8, w9, w10, w11, w12, w13, w14, w15, w16, w17,
     w18, w19, w20, _, _, w23, w24, w25, _, bias) = w
    name_ub = max(0.0, w[2]) + max(0.0, w[3]) + max(0.0, w[21]) + max(0.0, w[22]) + 3 * max(0.0, w[26])
    p23, p24 = max(0.0, w23), max(0.0, w24)

    def gate(ai, bi, n, o):
        a = A[ai]
        b = B[bi]
        z = bias + w18 * (o if o < 3 else 3)
        if a.core and b.core:
            ka, kb = nkc(a), nkc(b)
            z += w0 * n / max(1, ka if ka < kb else kb) + name_ub
            if a.compact == b.compact:
                z += w1
            elif truncated(a, b):
                z += w25
            z += w19 * log(freq[a.compact] + freq[b.compact]) + w20 * abs(len(a.core) - len(b.core))
        else:
            z += w4
        if a.legal and b.legal:
            z += w5 if a.legal == b.legal else w6
        doc = place = 0.0
        if a.juris and b.juris:
            if a.juris == b.juris:
                z += w7
                place += 1
            else:
                z += w8
        if a.city and b.city:
            if a.city == b.city:
                z += w9
                place += 1
            else:
                z += w10
        da, db = a.date, b.date
        if da and db:
            if da[0] != db[0]:
                z += w13
            elif da[1] and db[1]:
                if da[1] & db[1]:
                    z += w11
                    doc += 1
                else:
                    z += w13
            else:
                z += w12
        if a.addr and b.addr:
            if a.addr == b.addr:
                z += w14
                doc += 1
            else:
                z += w15
        if a.ref and b.ref:
            if a.ref == b.ref:
                z += w16
                doc += 1
            else:
                z += w17
        return z + p23 * doc + p24 * place

    return gate
