"""Match two company registers and write matches.csv (no header).

    python3 -I src/match.py register_a.csv register_b.csv matches.csv
"""
import csv
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile import model  # noqa: E402
from reconcile.blocking import candidates  # noqa: E402
from reconcile.features import NAMES, Featurizer, make_gate  # noqa: E402
from reconcile.pipeline import name_key_count  # noqa: E402
from reconcile.records import load_pair  # noqa: E402

MODEL = Path(__file__).resolve().parent / "model.json"
BUDGET_S = float(os.environ.get("RECONCILE_BUDGET_S", "80"))  # the limit is 90 s


def main(path_a, path_b, out):
    t0 = time.time()
    m = model.load(MODEL)
    if m["features"] != NAMES:
        sys.exit("model.json does not match the feature list; retrain with src/train.py")
    w, z_th = m["weights"], m["logit_threshold"]
    A, B = load_pair(path_a, path_b)
    feat = Featurizer(A, B, name_key_count)
    gate = make_gate(feat, w)
    t1 = time.time()
    kept = []
    last_a, stopped = -1, None
    for ai, bi, n, o in candidates(A, B):
        if ai != last_a:
            last_a = ai
            # Safety net for a very slow machine: a partial answer beats none.
            if ai % 500 == 0 and time.time() - t0 > BUDGET_S:
                stopped = ai
                break
        if gate(ai, bi, n, o) < z_th:
            continue  # cannot reach the threshold whatever the name comparison says
        if model.logit(feat(ai, bi, n, o), w) >= z_th:
            kept.append((A[ai].rid, B[bi].rid))
    pairs = sorted(set(kept))
    with open(out, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(pairs)
    if stopped is not None:
        print(f"WARNING: time budget of {BUDGET_S:.0f}s reached; stopped after {stopped} of {len(A)} A rows",
              file=sys.stderr)
    print(f"{len(pairs)} pairs written to {out} "
          f"(load {t1 - t0:.1f}s, match {time.time() - t1:.1f}s)", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
