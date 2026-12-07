#!/usr/bin/env python3
"""Fit a regular graticule lattice to shear-accumulator peaks, per sheet.

Stage 1 (fisk_grid2.sheared_profile) finds candidate graticule lines.
Stage 2 (here) fits x = x0 + k*d so that weak/missed lines are recovered and
spurious ones dropped, then reports the graticule bounding box in full-res px.
"""
import sys, json, math
import numpy as np, cv2
sys.path.insert(0, "/Users/muehlbucks/.openclaw/workspace/agents/chioff/staging/fisk-1944")
from fisk_grid2 import analyse


def fit_lattice(pos, cov, span, dmin_frac=0.07, dmax_frac=0.45):
    """Fit pos ~= x0 + k*d by exhaustive pair+divisor RANSAC.

    Stage 1 returns few peaks, some spurious (neatline edges) and some lines
    missed entirely, so an anchor-on-first-peak fit is fragile. Here every
    (pair, divisor) generates a candidate spacing and the one with the most
    inlier coverage wins. Spurious peaks simply fail to be inliers.
    """
    pos = np.asarray(sorted(pos), float)
    w = np.asarray([c for _, c in sorted(zip(pos.tolist(), cov))], float) if len(cov) == len(pos) else np.ones(len(pos))
    n = len(pos)
    if n < 2:
        return None
    lo_d, hi_d = span * dmin_frac, span * dmax_frac
    best = None
    for i in range(n):
        for j in range(i + 1, n):
            gap = pos[j] - pos[i]
            for m in range(1, 9):
                d = gap / m
                if not (lo_d <= d <= hi_d):
                    continue
                k = np.round((pos - pos[i]) / d)
                resid = np.abs(pos - (pos[i] + k * d))
                tol = max(0.012 * d, 8.0)
                inl = resid <= tol
                if inl.sum() < 2 or len(np.unique(k[inl])) != int(inl.sum()):
                    continue
                score = float(w[inl].sum()) + 0.25 * int(inl.sum())
                if best is None or score > best["score"]:
                    best = dict(d=d, inl=inl, score=score, anchor=float(pos[i]))
    if best is None:
        return None
    inl = best["inl"]
    p2, w2 = pos[inl], w[inl]
    k2 = np.round((p2 - best["anchor"]) / best["d"])
    if len(p2) >= 2:
        kk = k2 - k2.mean(); pp = p2 - p2.mean()
        d = float((w2 * kk * pp).sum() / max((w2 * kk * kk).sum(), 1e-9))
        x0 = float((w2 * (p2 - d * k2)).sum() / w2.sum())
    else:
        d, x0 = best["d"], best["anchor"]
    k2 = np.round((p2 - x0) / d).astype(int)
    lo, hi = int(k2.min()), int(k2.max())
    return {
        "spacing_px": round(d, 2),
        "count": hi - lo + 1,
        "observed": int(inl.sum()),
        "rejected_px": [round(float(v), 1) for v in pos[~inl]],
        "max_resid_px": round(float(np.abs(p2 - (x0 + d * k2)).max()), 1),
        "lines_px": [round(x0 + i * d, 1) for i in range(lo, hi + 1)],
    }


def extend(lines, d, cov, shrink, span, lo_thr=0.33):
    """Walk the lattice outward past the last DETECTED line.

    Stage-1 peak threshold is deliberately high, so edge graticule lines (short,
    partly in the collar, often broken) get missed. Accept an extension only if
    the coverage profile actually has evidence at the predicted spot.
    """
    def ev(x):
        i = int(round(x / shrink))
        w = max(2, int(round(0.004 * d / shrink)))
        lo, hi = max(0, i - w), min(len(cov), i + w + 1)
        return float(cov[lo:hi].max()) if hi > lo else 0.0
    out = list(lines)
    while True:
        x = out[0] - d
        if x < 0.004 * span or ev(x) < lo_thr:
            break
        out.insert(0, round(x, 1))
    while True:
        x = out[-1] + d
        if x > 0.996 * span or ev(x) < lo_thr:
            break
        out.append(round(x, 1))
    return out


def sheet(path):
    a = analyse(path)
    W, H = a["size"]
    shrink = a["shrink"]
    mer, par = a["meridians"], a["parallels"]
    lm = fit_lattice([m["x_top"] for m in mer], [m["cov"] for m in mer], W)
    lp = fit_lattice([p["y_left"] for p in par], [p["cov"] for p in par], H)
    out = {"file": path.split("/")[-1], "size": [W, H],
           "raw_meridians": mer, "raw_parallels": par,
           "lattice_x": lm, "lattice_y": lp}
    if lm:
        lm["lines_px"] = extend(lm["lines_px"], lm["spacing_px"], a["_cov_x"], shrink, W)
        lm["count"] = len(lm["lines_px"])
    if lp:
        lp["lines_px"] = extend(lp["lines_px"], lp["spacing_px"], a["_cov_y"], shrink, H)
        lp["count"] = len(lp["lines_px"])
    if lm and lp:
        out["graticule_box_px"] = {
            "x0": lm["lines_px"][0], "x1": lm["lines_px"][-1],
            "y0": lp["lines_px"][0], "y1": lp["lines_px"][-1],
            "nx": lm["count"], "ny": lp["count"],
        }
    return out


if __name__ == "__main__":
    res = []
    for p in sys.argv[1:]:
        try:
            res.append(sheet(p))
        except Exception as e:
            res.append({"file": p, "error": repr(e)})
        print(json.dumps(res[-1]), flush=True)
