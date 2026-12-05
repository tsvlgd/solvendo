"""Match two company registers and write matches.csv (no header).

    python3 -I src/match.py register_a.csv register_b.csv matches.csv
"""
import csv
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile import model  # noqa: E402
from reconcile.blocking import candidates  # noqa: E402
from reconcile.features import NAMES, Featurizer  # noqa: E402
from reconcile.pipeline import name_key_count  # noqa: E402
from reconcile.records import load  # noqa: E402

MODEL = Path(__file__).resolve().parent / "model.json"


def main(path_a, path_b, out):
    t0 = time.time()
    m = model.load(MODEL)
    if m["features"] != NAMES:
        sys.exit("model.json does not match the feature list; retrain with src/train.py")
    w, th, margin = m["weights"], m["threshold"], m["margin"]
    A, B = load(path_a), load(path_b)
    feat = Featurizer(A, B, name_key_count)
    t1 = time.time()
    best = defaultdict(float)
    kept = []
    z_th = math.log(th / (1 - th))
    for ai, bi, n, o in candidates(A, B):
        f = feat.cheap(ai, bi, n, o)
        z = model.logit(f, w)
        if z + feat.upper_bound(w, f) < z_th:
            continue  # cannot reach the threshold whatever the name comparison says
        s = model.sigmoid(model.logit(feat.finish(f, ai, bi, n), w))
        if s >= th:
            kept.append((ai, bi, s))
            if s > best[ai]:
                best[ai] = s
    pairs = sorted({(A[ai].rid, B[bi].rid) for ai, bi, s in kept if s >= best[ai] - margin})
    with open(out, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(pairs)
    print(f"{len(pairs)} pairs written to {out} "
          f"(load {t1 - t0:.1f}s, match {time.time() - t1:.1f}s)", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
