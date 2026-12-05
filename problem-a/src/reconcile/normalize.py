"""Field normalisation for company register rows.

Every rule here is generic (legal forms, common abbreviations, date
formats). No rule names a specific company.
"""
import re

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

_SPLIT = re.compile(r"[^a-z0-9]+")


def name_tokens(name):
    """Lowercase, expand '&', drop dots so 'L.L.C.' becomes 'llc', map abbreviations."""
    s = name.lower().replace("o/s", " overseas ")
    s = s.replace("&", " and ").replace(".", "").replace("'", "")
    for pat, rep in PHRASES:
        s = pat.sub(rep, s)
    return [ABBREV.get(t, t) for t in _SPLIT.split(s) if t]


def split_name(name):
    """Return (core tokens, legal form tokens). 'and' is noise in both."""
    core, legal = [], []
    for t in name_tokens(name):
        if t == "and":
            continue
        (legal if t in LEGAL else core).append(t)
    return core, legal


def city_key(city):
    """Cities are often cut to three letters ('SIN'), or replaced by an address."""
    if not city:
        return ""
    part = city.rsplit(",", 1)[-1]
    s = _SPLIT.sub("", part.lower())
    return s[:3]


def address_key(addr):
    return " ".join(t for t in _SPLIT.split(addr.lower()) if t)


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
