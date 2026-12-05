"""Train on one half of the sample key, measure on the other half.

The sample key lists 2,500 A rows with all their true B matches (or none).
Precision is only measurable on predicted pairs whose A row is in the sample,
so every number here is restricted to sampled A rows.

    python3 -I src/evaluate.py data/register_a.csv data/register_b.csv data/sample_key.csv
"""
import csv
import random
import sys
import time
from collections import defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from reconcile import model  # noqa: E402
from reconcile.features import NAMES  # noqa: E402
from reconcile.pipeline import build  # noqa: E402


def read_key(path):
    truth, ids = defaultdict(set), set()
    with open(path, newline="") as f:
        for a, b in list(csv.reader(f))[1:]:
            ids.add(a)
            if b:
                truth[a].add(b)
    return ids, truth


def prf(pred, truth, ids):
    pred = {(a, b) for a, b in pred if a in ids}
    gold = {(a, b) for a in ids for b in truth.get(a, ())}
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0), tp, len(pred), len(gold)


def select(scored, th, margin):
    """Keep pairs above threshold that are also within margin of the A row's best score."""
    best = defaultdict(float)
    for a, b, s in scored:
        if s > best[a]:
            best[a] = s
    return [(a, b) for a, b, s in scored if s >= th and s >= best[a] - margin]


def best_threshold(scored, truth, ids):
    best = (0, 0.5, 1.0)
    for m in (1.0, 0.5, 0.3, 0.2, 0.1, 0.05):
        for t in [i / 100 for i in range(5, 100)]:
            f1 = prf(select(scored, t, m), truth, ids)[2]
            best = max(best, (f1, t, m))
    return best[1], best[2]


def main(pa, pb, pk, out_model=None):
    ids, truth = read_key(pk)
    t0 = time.time()
    A, B, rows = build(pa, pb, only_a=ids)
    print(f"built {len(rows)} candidate rows for sampled A in {time.time() - t0:.1f}s")
    gold = {(a, b) for a in ids for b in truth.get(a, ())}
    got = {(A[ai].rid, B[bi].rid) for ai, bi, _ in rows}
    print(f"blocking recall on sample: {len(gold & got) / len(gold):.4f}")

    half = lambda rid: int(rid[1:]) % 2  # deterministic split by record id
    train = {a for a in ids if half(a) == 0}
    test = ids - train

    def xy(part):
        X, y = [], []
        for ai, bi, x in rows:
            a = A[ai].rid
            if a in part:
                X.append(x)
                y.append(1 if B[bi].rid in truth.get(a, ()) else 0)
        return X, y

    X, y = xy(train)
    t0 = time.time()
    w = model.fit(X, y)
    print(f"trained on {len(X)} rows ({sum(y)} positive) in {time.time() - t0:.1f}s")
    for n, v in zip(NAMES + ["bias"], w):
        print(f"  {n:12} {v:+.2f}")

    scored = [(A[ai].rid, B[bi].rid, model.score(w, x)) for ai, bi, x in rows]
    th, margin = best_threshold([s for s in scored if s[0] in train], truth, train)
    chosen = set(select(scored, th, margin))
    for label, part in (("train", train), ("holdout", test)):
        p, r, f1, tp, np_, ng = prf(chosen, truth, part)
        print(f"{label:8} threshold {th:.2f} margin {margin}  P {p:.4f}  R {r:.4f}  F1 {f1:.4f}  tp {tp} pred {np_} gold {ng}")

    # Bootstrap over holdout A rows for an interval on F1.
    rng = random.Random(7)
    test_l = sorted(test)
    pred = defaultdict(set)
    for a, b in chosen:
        pred[a].add(b)
    f1s = []
    for _ in range(1000):
        tp = npred = ngold = 0
        for a in (rng.choice(test_l) for _ in test_l):
            P, G = pred.get(a, set()), truth.get(a, set())
            tp += len(P & G)
            npred += len(P)
            ngold += len(G)
        p = tp / npred if npred else 0
        r = tp / ngold if ngold else 0
        f1s.append(2 * p * r / (p + r) if p + r else 0)
    f1s.sort()
    print(f"holdout F1 95% interval: {f1s[25]:.4f} to {f1s[975]:.4f}")

    errors = [(a, b, s) for a, b, s in scored if a in test and (((a, b) in chosen) != (b in truth.get(a, ())))]
    return w, th, margin, errors, A, B


if __name__ == "__main__":
    main(*sys.argv[1:4])
