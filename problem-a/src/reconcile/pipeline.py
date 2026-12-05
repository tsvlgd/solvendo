"""End to end: load both registers, block, featurise, score, choose pairs."""
from functools import lru_cache

from . import model
from .blocking import _name_keys, candidates
from .features import Featurizer
from .records import load


@lru_cache(maxsize=None)
def _nk(core, dels):
    return len(_name_keys(core, dels))


def name_key_count(r):
    return _nk(r.core, r.dels)


def build(path_a, path_b, only_a=None):
    """Return (A, B, list of (ai, bi, features)). only_a limits to some A record ids."""
    A, B = load(path_a), load(path_b)
    feat = Featurizer(A, B, name_key_count)
    allowed = None
    if only_a is not None:
        allowed = {i for i, r in enumerate(A) if r.rid in only_a}
    rows = []
    for ai, bi, n, o in candidates(A, B):
        if allowed is not None and ai not in allowed:
            continue
        rows.append((ai, bi, feat(ai, bi, n, o)))
    return A, B, rows


def predict(A, B, rows, weights, threshold):
    return [(A[ai].rid, B[bi].rid) for ai, bi, x in rows if model.score(weights, x) >= threshold]
