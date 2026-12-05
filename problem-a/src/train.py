"""Fit the shipped model and write src/model.json.

Weights are fit on every sampled A row. The threshold is tuned
on out of fold scores (each row scored by a model that never saw it), so
it is not flattered by the training fit.

    python3 -I src/train.py data/register_a.csv data/register_b.csv data/sample_key.csv
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import cross_validate, tune  # noqa: E402
from reconcile import model  # noqa: E402
from reconcile.features import NAMES  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    cv = cross_validate(*sys.argv[1:4])
    truth = cv["truth"]
    z_th = tune(cv["oof"], truth, cv["ids"])
    w = model.fit([x for _, _, x in cv["data"]], [1 if b in truth.get(a, ()) else 0 for a, b, _ in cv["data"]])
    out = Path(__file__).resolve().parent / "model.json"
    with open(out, "w") as f:
        json.dump({"features": NAMES, "weights": w, "logit_threshold": z_th}, f, indent=1)
    for n, v in zip(NAMES + ["bias"], w):
        print(f"  {n:14} {v:+.2f}")
    print(f"wrote {out}: logit threshold {z_th}, {len(cv['data'])} training pairs")
