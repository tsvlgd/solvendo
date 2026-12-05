"""Measure the matcher with 5 fold cross validation on the sample key.

The sample key lists 2,500 A rows with all their true B matches (or none).
Precision can only be measured on predicted pairs whose A row is in the
sample, so every number here is restricted to sampled A rows.

Each sampled A row is scored by a model that never saw it: weights are fit
on the other four folds, and the threshold is tuned on those
four folds too. Results from the five folds are pooled.

    python3 -I src/evaluate.py data/register_a.csv data/register_b.csv data/sample_key.csv
"""
import csv
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile import model  # noqa: E402
from reconcile.features import NAMES  # noqa: E402
from reconcile.pipeline import build  # noqa: E402

FOLDS = 5
THRESHOLDS = [i / 4 for i in range(-12, 13)]  # logit units, -3 to 3


def read_key(path):
    truth, ids = defaultdict(set), set()
    with open(path, newline="") as f:
        for a, b in list(csv.reader(f))[1:]:
            ids.add(a)
            if b:
                truth[a].add(b)
    return ids, truth


def select(scored, z_th):
    return {(a, b) for a, b, z in scored if z >= z_th}


def prf(pred, truth, ids):
    pred = {(a, b) for a, b in pred if a in ids}
    gold = {(a, b) for a in ids for b in truth.get(a, ())}
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0), tp, len(pred), len(gold)


def tune(scored, truth, ids):
    best = (-1.0, 0.0)
    for t in THRESHOLDS:
        f1 = prf(select(scored, t), truth, ids)[2]
        if f1 > best[0]:
            best = (f1, t)
    return best[1]


def fold_of(rid):
    return (int(rid[1:]) * 2654435761 >> 7) % FOLDS  # fixed pseudo random split by id


def bootstrap(pred, truth, ids, n=2000, seed=7):
    """Resample A rows with replacement; return 95% intervals for P, R, F1."""
    rng = random.Random(seed)
    by_a = defaultdict(set)
    for a, b in pred:
        by_a[a].add(b)
    rows = [(len(by_a[a] & truth.get(a, set())), len(by_a[a]), len(truth.get(a, ()))) for a in sorted(ids)]
    out = []
    for _ in range(n):
        tp = npred = ngold = 0
        for _ in rows:
            t, p, g = rows[int(rng.random() * len(rows))]
            tp += t
            npred += p
            ngold += g
        p = tp / npred if npred else 0.0
        r = tp / ngold if ngold else 0.0
        out.append((p, r, 2 * p * r / (p + r) if p + r else 0.0))
    lo, hi = int(n * 0.025), int(n * 0.975)
    return [(sorted(x[i] for x in out)[lo], sorted(x[i] for x in out)[hi]) for i in range(3)]


def cross_validate(pa, pb, pk, verbose=True):
    ids, truth = read_key(pk)
    t0 = time.time()
    A, B, rows = build(pa, pb, only_a=ids)
    data = [(A[ai].rid, B[bi].rid, x) for ai, bi, x in rows]
    gold = {(a, b) for a in ids for b in truth.get(a, ())}
    if verbose:
        print(f"{len(data)} candidate pairs for {len(ids)} sampled A rows ({time.time() - t0:.1f}s)")
        print(f"blocking recall: {len(gold & {(a, b) for a, b, _ in data}) / len(gold):.4f}")
    pooled, oof = set(), []
    for k in range(FOLDS):
        tr = [(a, b, x) for a, b, x in data if fold_of(a) != k]
        te = [(a, b, x) for a, b, x in data if fold_of(a) == k]
        w = model.fit([x for _, _, x in tr], [1 if b in truth.get(a, ()) else 0 for a, b, _ in tr])
        tr_ids = {a for a in ids if fold_of(a) != k}
        te_ids = ids - tr_ids
        z_th = tune([(a, b, model.logit(x, w)) for a, b, x in tr], truth, tr_ids)
        te_scored = [(a, b, model.logit(x, w)) for a, b, x in te]
        chosen = select(te_scored, z_th)
        pooled |= chosen
        oof += te_scored
        if verbose:
            p, r, f1, tp, np_, ng = prf(chosen, truth, te_ids)
            print(f"  fold {k}: threshold {z_th:+.2f}  P {p:.4f} R {r:.4f} F1 {f1:.4f}  ({len(te_ids)} A rows)")
    p, r, f1, tp, np_, ng = prf(pooled, truth, ids)
    ci = bootstrap(pooled, truth, ids)
    if verbose:
        print(f"pooled out of fold: P {p:.4f}  R {r:.4f}  F1 {f1:.4f}   tp {tp} predicted {np_} true {ng}")
        print(f"95% intervals: P {ci[0][0]:.4f} to {ci[0][1]:.4f}, R {ci[1][0]:.4f} to {ci[1][1]:.4f}, F1 {ci[2][0]:.4f} to {ci[2][1]:.4f}")
    return {"ids": ids, "truth": truth, "data": data, "oof": oof, "pooled": pooled,
            "p": p, "r": r, "f1": f1, "ci": ci, "A": A, "B": B}


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    cross_validate(*sys.argv[1:4])
