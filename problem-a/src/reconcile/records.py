"""Load a register CSV into compact, normalised records."""
import csv
from functools import lru_cache

from .normalize import address_key, city_key, parse_date, split_name


class Rec:
    """One normalised register row. Plain class with __slots__ so Python 3.6+ works.

    core     core name tokens, in order
    compact  core tokens joined without spaces
    legal    legal form tokens
    date     (year, frozenset of (month, day)) or None
    ref      registry_ref digits without the file prefix
    dels     per core token: the token and its one deletion variants
    """
    __slots__ = ("rid", "core", "compact", "legal", "juris", "city", "addr", "date", "ref", "dels")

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


def load(path):
    recs = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            core, legal = split_name(row.get("name", "") or "")
            # A missing address sometimes sits in the city field.
            city_raw = row.get("city", "") or ""
            addr_raw = row.get("address_line", "") or ""
            if not addr_raw and "," in city_raw:
                addr_raw = city_raw
            ref = (row.get("registry_ref", "") or "").strip()
            recs.append(Rec(
                rid=row["record_id"].strip(),
                core=tuple(core),
                compact="".join(core),
                legal=frozenset(legal),
                juris=(row.get("jurisdiction", "") or "").strip().upper(),
                city=city_key(city_raw),
                addr=address_key(addr_raw),
                date=parse_date(row.get("incorporated", "") or ""),
                ref=ref[1:] if len(ref) > 1 and ref[0].isalpha() else ref,
                dels=tuple(deletions(t) for t in core),
            ))
    return recs
