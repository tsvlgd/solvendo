"""Logistic regression in plain Python (Newton's method), so nothing needs installing."""
import json
import math
from operator import mul


def _solve(H, g):
    """Solve H x = g by Gaussian elimination with partial pivoting."""
    n = len(g)
    M = [row[:] + [g[i]] for i, row in enumerate(H)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c] or 1e-12
        for r in range(c + 1, n):
            k = M[r][c] / piv
            if k:
                for j in range(c, n + 1):
                    M[r][j] -= k * M[c][j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][j] * x[j] for j in range(r + 1, n))) / (M[r][r] or 1e-12)
    return x


def sigmoid(z):
    if z < -40:
        return 0.0
    if z > 40:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def fit(X, y, l2=1.0, iters=12):
    """Return weights, last one is the bias. l2 keeps rare features from blowing up."""
    d = len(X[0]) + 1
    w = [0.0] * d
    for _ in range(iters):
        g = [0.0] * d
        H = [[0.0] * d for _ in range(d)]
        for xi, yi in zip(X, y):
            x = xi + [1.0]
            p = sigmoid(sum(a * b for a, b in zip(w, x)))
            r = p - yi
            s = p * (1 - p)
            for j in range(d):
                if x[j]:
                    g[j] += r * x[j]
                    sx = s * x[j]
                    Hj = H[j]
                    for k in range(d):
                        if x[k]:
                            Hj[k] += sx * x[k]
        for j in range(d - 1):
            g[j] += l2 * w[j]
            H[j][j] += l2
        step = _solve(H, g)
        w = [a - b for a, b in zip(w, step)]
        if max(abs(s) for s in step) < 1e-6:
            break
    return w


def logit(x, w):
    return sum(map(mul, w, x)) + w[-1]


def score(w, x):
    return sigmoid(logit(x, w))


def save(path, names, w, threshold):
    with open(path, "w") as f:
        json.dump({"features": names, "weights": w, "threshold": threshold}, f, indent=1)


def load(path):
    with open(path) as f:
        return json.load(f)
