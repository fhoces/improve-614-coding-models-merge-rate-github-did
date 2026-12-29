"""Linear probability model with developer and calendar-day fixed effects, clustered standard errors (section 3.5)."""
import os, sys
import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as S


def codes(values):
    _, inv = np.unique(np.asarray(values), return_inverse=True)
    return inv


def demean(M, groups, tol=S.AP_TOLERANCE, max_iter=S.AP_MAX_ITER):
    """Alternating projections: remove the means of each set of groups until the largest change is below tol."""
    M = M.astype(float).copy()
    counts = [np.bincount(g) for g in groups]
    for it in range(max_iter):
        delta = 0.0
        for g, c in zip(groups, counts):
            for j in range(M.shape[1]):
                m = np.bincount(g, weights=M[:, j], minlength=len(c)) / c
                M[:, j] -= m[g]
                delta = max(delta, np.abs(m).max())
        if delta < tol:
            return M, it + 1
    raise RuntimeError("alternating projections did not converge")


def fit(rows, cluster_by=S.CLUSTER):
    dev = codes([r["dev"] for r in rows])
    day = codes([r["day"] for r in rows])
    y = np.array([r["y"] for r in rows], float)
    ph = [r["phase"] for r in rows]
    tr = np.array([r["treated"] for r in rows])
    names = ["P0", "P1", "P3"]
    X = np.column_stack([(tr == 1) & (np.array(ph) == p) for p in names]).astype(float)
    Z, iters = demean(np.column_stack([y, X]), [dev, day])
    yd, Xd = Z[:, 0], Z[:, 1:]
    XtX_inv = np.linalg.inv(Xd.T @ Xd)
    b = XtX_inv @ (Xd.T @ yd)
    u = yd - Xd @ b
    cl = dev if cluster_by == "developer" else np.arange(len(rows))
    G = cl.max() + 1
    S_ = np.zeros((Xd.shape[1], Xd.shape[1]))
    scores = np.zeros((G, Xd.shape[1]))
    for j in range(Xd.shape[1]):
        scores[:, j] = np.bincount(cl, weights=Xd[:, j] * u, minlength=G)
    S_ = scores.T @ scores
    N = len(rows)
    K = Xd.shape[1] + (day.max() + 1 - 1)          # developer effects nested in clusters, not counted
    if cluster_by != "developer":
        K += dev.max() + 1 - 1
    adj = G / (G - 1) * (N - 1) / (N - K)
    V = adj * XtX_inv @ S_ @ XtX_inv
    c = np.array([0.0, 0.5, 0.5])
    est = float(c @ b)
    se = float(np.sqrt(c @ V @ c))
    t = stats.t.ppf(0.975, G - 1)
    return {"N": N, "developers": int(dev.max() + 1), "days": int(day.max() + 1), "clusters": int(G), "iterations": iters,
            "b": dict(zip(names, b.tolist())), "se": dict(zip(names, np.sqrt(np.diag(V)).tolist())),
            "contrast": est, "contrast_se": se, "contrast_ci": [est - t * se, est + t * se],
            "placebo": float(b[0]), "placebo_ci": [float(b[0] - t * np.sqrt(V[0, 0])), float(b[0] + t * np.sqrt(V[0, 0]))]}
