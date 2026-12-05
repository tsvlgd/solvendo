"""Field normalisation for company register rows.

Every rule here is generic (legal forms, common abbreviations, date
formats). No rule names a specific company.
"""
import re
import unicodedata

# Abbreviations mapped to one canonical word. Applied token by token.
ABBREV = {
    "limited": "ltd", "private": "pvt", "p": "pvt",
    "corporation": "corp", "incorporated": "inc", "company": "co",
    "aktiengesellschaft": "ag", "intl": "international", "bros": "brothers",
    "tech": "technologies", "technology": "technologies",
    "pharma": "pharmaceuticals", "infra": "infrastructure",
    "elec": "electronics", "inds": "industries", "ind": "industries",
    "engg": "engineering", "eng": "engineering", "chem": "chemicals",
    "ent": "enterprises", "mfg": "manufacturing", "svcs": "services",
    "natl": "national", "grp": "group", "hldgs": "holdings",
}

# Multi word legal forms collapsed before the token map.
PHRASES = [
    (re.compile(r"\bkabushiki kaisha\b"), "kk"),
    (re.compile(r"\bpublic limited company\b"), "plc"),
    (re.compile(r"\bsociete anonyme\b"), "sa"),
]

# Tokens that describe legal form, not identity.
LEGAL = {
    "ltd", "pvt", "llc", "plc", "kk", "ag", "gmbh", "sa", "sarl", "ltda",
    "nv", "bv", "fze", "fzco", "inc", "corp", "pte", "co", "srl", "spa",
    "oy", "ab", "as", "pty", "bhd", "sdn", "lp", "llp", "tda",
}

_SPLIT = re.compile(r"[\W_]+")  # same as [^a-z0-9]+ for ASCII; keeps non Latin letters as tokens


def fold(s):
    """Lowercase and strip accents so 'Müller' equals 'Muller'. ASCII text is returned as is."""
    s = s.lower()
    if s.isascii():
        return s
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def raw_tokens(name):
    """Lowercase, expand '&' and 'O/S', drop dots so 'L.L.C.' becomes 'llc'. No abbreviation map yet."""
    s = fold(name).replace("o/s", " overseas ")
    s = s.replace("&", " and ").replace(".", "").replace("'", "")
    if "kaisha" in s or "company" in s or "societe" in s:
        for pat, rep in PHRASES:
            s = pat.sub(rep, s)
    return [t for t in _SPLIT.split(s) if t]


def _dels(tok):
    out = {tok}
    out.update(tok[:i] + tok[i + 1:] for i in range(len(tok)))
    return out


class Vocab:
    """Word counts over both files, used to repair typos and broken spacing.

    A typo sits one edit from a word that is at least RATIO times more
    frequent; two real words or brands one edit apart have similar counts.
    Nothing is hard coded: the word list comes from the files being matched.
    """
    MIN_COMMON = 5   # a token seen this often is treated as a real word
    RATIO = 20       # a correction must be this many times more frequent

    def __init__(self, token_lists):
        counts = {}
        for toks in token_lists:
            for t in toks:
                counts[t] = counts.get(t, 0) + 1
        self.counts = counts
        self.common = {t for t, c in counts.items() if c >= self.MIN_COMMON}
        self._near = {}
        for t in self.common:
            if len(t) >= 3:
                for d in _dels(t):
                    self._near.setdefault(d, []).append(t)
        self._fixed = {}

    def spell(self, tok):
        """Return the common word one edit away, or tok when none is clearly meant."""
        hit = self._fixed.get(tok)
        if hit is not None:
            return hit
        out = tok
        if len(tok) >= 3 and not tok.isdigit():
            mine = self.counts.get(tok, 0)
            cands = {c for d in _dels(tok) for c in self._near.get(d, ()) if c != tok}
            if len(tok) < 5:  # short words: only swapped letters count as a typo ('pet' for 'pte')
                key = sorted(tok)
                cands = {c for c in cands if sorted(c) == key}
            ranked = sorted(cands, key=lambda c: -self.counts[c])
            if ranked and self.counts[ranked[0]] >= self.RATIO * max(1, mine):
                clear = len(ranked) == 1 or self.counts[ranked[1]] < 0.2 * self.counts[ranked[0]]
                if clear:
                    out = ranked[0]
        self._fixed[tok] = out
        return out

    def repair(self, toks):
        """Fix moved, missing or extra spaces, then spelling."""
        common = self.common
        if all(t in common for t in toks):
            return [self.spell(t) for t in toks]
        out = []
        i, n = 0, len(toks)
        while i < n:
            t = toks[i]
            nxt = toks[i + 1] if i + 1 < n else None
            if nxt is not None and (t not in common or nxt not in common):
                if t + nxt in common:                                   # 'fin ance'
                    out.append(t + nxt)
                    i += 2
                    continue
                if len(t) > 1 and t[:-1] in common and t[-1] + nxt in common:   # 'powerl tda'
                    out += [t[:-1], t[-1] + nxt]
                    i += 2
                    continue
                if len(nxt) > 1 and t + nxt[0] in common and nxt[1:] in common:  # 'an dsons'
                    out += [t + nxt[0], nxt[1:]]
                    i += 2
                    continue
            if t not in common and len(t) >= 5:                          # 'financepte'
                best = None
                for k in range(2, len(t) - 1):
                    u, v = t[:k], t[k:]
                    if u in common and v in common:
                        score = min(self.counts[u], self.counts[v])
                        if best is None or score > best[0]:
                            best = (score, u, v)
                if best:
                    out += [best[1], best[2]]
                    i += 1
                    continue
            out.append(t)
            i += 1
        return [self.spell(t) for t in out]


def split_name(name, vocab=None, toks=None):
    """Return (core tokens, legal form tokens).

    'and' is dropped, except that '& Co' inside a name is part of its
    identity ('Eriith & Co Bearings' is not 'Eriith Bearings'), so it
    becomes the core token 'andco'.
    """
    if toks is None:
        toks = raw_tokens(name)
    if vocab is not None:
        toks = vocab.repair(toks)
    toks = [ABBREV.get(t, t) for t in toks]
    core, legal = [], []
    for i, t in enumerate(toks):
        if t == "and":
            continue
        if t == "co" and i > 0 and toks[i - 1] == "and":
            core.append("andco")
            continue
        (legal if t in LEGAL else core).append(t)
    return core, legal


def city_key(city):
    """Cities are often cut to three letters ('SIN'), or replaced by an address."""
    if not city:
        return ""
    part = city.rsplit(",", 1)[-1]
    s = _SPLIT.sub("", fold(part))
    return s[:3]


def address_key(addr):
    return " ".join(t for t in _SPLIT.split(fold(addr)) if t)


_MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)}
_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_SLASH = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_TEXT = re.compile(r"^(\d{1,2}) ([a-z]{3})[a-z]* (\d{4})$")
_YEAR = re.compile(r"^(\d{4})$")


def parse_date(s):
    """Return (year, frozenset of (month, day)) or None.

    Slash dates are ambiguous between day first and month first in both
    files, so both readings are kept. A year alone gives an empty set.
    """
    s = s.strip().lower()
    if not s:
        return None
    m = _ISO.match(s)
    if m:
        return int(m[1]), frozenset({(int(m[2]), int(m[3]))})
    m = _SLASH.match(s)
    if m:
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        opts = {(mo, d) for mo, d in ((b, a), (a, b)) if 1 <= mo <= 12 and 1 <= d <= 31}
        return y, frozenset(opts)
    m = _TEXT.match(s)
    if m and m[2] in _MONTHS:
        return int(m[3]), frozenset({(_MONTHS[m[2]], int(m[1]))})
    m = _YEAR.match(s)
    if m:
        return int(m[1]), frozenset()
    return None
