"""Fit the final model on every sampled A row and write src/model.json.

Threshold and margin come from the holdout procedure in evaluate.py,
then the weights are refit on the whole sample key.

    python3 -I src/train.py data/register_a.csv data/register_b.csv data/sample_key.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import main as evaluate, read_key  # noqa: E402
from reconcile import model  # noqa: E402
from reconcile.features import NAMES  # noqa: E402
from reconcile.pipeline import build  # noqa: E402

if __name__ == "__main__":
    pa, pb, pk = sys.argv[1:4]
    _, th, margin, _, _, _ = evaluate(pa, pb, pk)
    ids, truth = read_key(pk)
    A, B, rows = build(pa, pb, only_a=ids)
    X = [x for _, _, x in rows]
    y = [1 if B[bi].rid in truth.get(A[ai].rid, ()) else 0 for ai, bi, _ in rows]
    w = model.fit(X, y)
    out = Path(__file__).resolve().parent / "model.json"
    with open(out, "w") as f:
        import json
        json.dump({"features": NAMES, "weights": w, "threshold": th, "margin": margin}, f, indent=1)
    print(f"wrote {out}: threshold {th}, margin {margin}, trained on {len(X)} rows")
