"""Load a register CSV into compact, normalised records."""
import csv
import re
from functools import lru_cache

from .normalize import Vocab, address_key, city_key, fold, parse_date, raw_tokens, split_name


class Rec:
    """One normalised register row. Plain class with __slots__ so Python 3.6+ works.

    core     core name tokens, in order
    compact  core tokens joined without spaces
    rawc     the whole name, lowercase letters and digits only (for truncation checks)
    legal    legal form tokens
    date     (year, frozenset of (month, day)) or None
    ref      registry_ref digits without the file prefix
    dels     per core token: the token and its one deletion variants
    """
    __slots__ = ("rid", "core", "compact", "rawc", "legal", "juris", "city", "addr", "date", "ref", "dels")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


@lru_cache(maxsize=None)
def deletions(tok):
    """The token plus every string with one character removed (symmetric delete)."""
    out = {tok}
    if len(tok) > 3:
        out.update(tok[:i] + tok[i + 1:] for i in range(len(tok)))
    return frozenset(out)


COLUMNS = ("record_id", "name", "jurisdiction", "city", "address_line", "incorporated", "registry_ref")


def _read(path):
    """Read a register as a list of dicts with the seven expected keys.

    Tolerant on purpose, because the scored files are unseen: accepts a byte
    order mark, falls back to Latin-1 when the file is not UTF-8, matches
    header names ignoring case and spaces, takes the first column as the id
    if no 'record_id' header exists, and treats short rows as blank fields.
    """
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            table = list(csv.reader(f))
    except UnicodeDecodeError:
        with open(path, newline="", encoding="latin-1") as f:
            table = list(csv.reader(f))
    if not table:
        return []
    header = [h.strip().lower().replace(" ", "_") for h in table[0]]
    pos = {c: header.index(c) for c in COLUMNS if c in header}
    pos.setdefault("record_id", 0)
    rows = []
    for raw in table[1:]:
        row = {c: (raw[i] if i < len(raw) else "") for c, i in pos.items()}
        if row["record_id"].strip():
            rows.append(row)
    return rows


_NOT_ALNUM = re.compile(r"[\W_]+")


def _records(rows, toks, vocab):
    recs = []
    for row, tk in zip(rows, toks):
        name_raw = row.get("name", "") or ""
        core, legal = split_name(name_raw, vocab, tk)
        city_raw = row.get("city", "") or ""
        addr_raw = row.get("address_line", "") or ""
        # A missing address sometimes sits in the city field, and a missing
        # city can be read from the end of the address.
        if not addr_raw and "," in city_raw:
            addr_raw = city_raw
        if not city_raw and "," in addr_raw:
            city_raw = addr_raw
        ref = (row.get("registry_ref", "") or "").strip()
        recs.append(Rec(
            rid=row["record_id"].strip(),
            core=tuple(core),
            compact="".join(core),
            rawc=_NOT_ALNUM.sub("", fold(name_raw)),
            legal=frozenset(legal),
            juris=(row.get("jurisdiction", "") or "").strip().upper(),
            city=city_key(city_raw),
            addr=address_key(addr_raw),
            date=parse_date(row.get("incorporated", "") or ""),
            ref=ref[1:] if len(ref) > 1 and ref[0].isalpha() else ref,
            dels=tuple(deletions(t) for t in core),
        ))
    return recs


def load_pair(path_a, path_b):
    """Load both registers. The vocabulary for typo repair comes from both files together."""
    rows_a, rows_b = _read(path_a), _read(path_b)
    toks_a = [raw_tokens(r.get("name", "") or "") for r in rows_a]
    toks_b = [raw_tokens(r.get("name", "") or "") for r in rows_b]
    vocab = Vocab(toks_a + toks_b)
    return _records(rows_a, toks_a, vocab), _records(rows_b, toks_b, vocab)
