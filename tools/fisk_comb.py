#!/usr/bin/env python3
"""Comb search with a STRONG spacing prior, from sheet 1's verified geometry.

Free-form lattice RANSAC (fisk_lattice) and tick detection (fisk_ticks) both
produced inconsistent spacings on sheets 2-15 because the graticule is buried
under dense meander-scroll colour. But every Plate 22 sheet is the same plate
at the same scale, so the 5-arcminute spacing is known a priori from sheet 1:
  dx ~ 1618 px, dy ~ 2036 px  (4.54-4.57 m/px, ~z15 native)

So don't search for a spacing - search only for PHASE. One free parameter per
axis, scored against the sheared dark-coverage profile. Far more robust.
"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, "/Users/muehlbucks/.openclaw/workspace/agents/chioff/staging/fisk-1944")
from fisk_grid2 import sheared_profile
cv2.setNumThreads(4)

SHRINK = 4
DX, DY = 1618.4, 2036.1          # px per 5 arcmin, from sheet 1
TOL = 0.035                      # +/- 3.5% on spacing (scan scale variation)


def comb_fit(cov, d_nom, shrink, span_px, tol=TOL, nd=41, w=2):
    """Maximise mean coverage over a uniform comb. Returns (d, lines, score)."""
    n = len(cov)
    best = None
    for d in np.linspace(d_nom * (1 - tol), d_nom * (1 + tol), nd):
        ds = d / shrink
        for ph in np.arange(0.0, ds, 1.0):
            idx = np.arange(ph, n, ds)
            idx = idx[(idx >= 2) & (idx < n - 2)]
            if len(idx) < 4:
                continue
            ii = np.round(idx).astype(int)
            vals = np.stack([cov[np.clip(ii + k, 0, n - 1)] for k in range(-w, w + 1)])
            v = vals.max(axis=0)
            # mean beats sum: do not reward combs that merely have more teeth
            score = float(v.mean()) * min(len(v), 8) / 8.0
            if best is None or score > best[2]:
                best = (float(d), ii * shrink, score, float(v.min()), v.round(3).tolist())
    return best


def sheet(path):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    H, W = im.shape
    sm = cv2.resize(im, (W // SHRINK, H // SHRINK), interpolation=cv2.INTER_AREA)
    h, w = sm.shape
    dark = (sm < 165).astype(np.uint8)
    tl = list(range(-40, 41, 2))
    covx, _ = sheared_profile(dark[int(h*0.05):int(h*0.95), :], tl)
    covy, _ = sheared_profile(dark[:, int(w*0.05):int(w*0.95)].T, tl)
    bx = comb_fit(covx, DX, SHRINK, W)
    by = comb_fit(covy, DY, SHRINK, H)
    out = {"file": path.split("/")[-1], "size": [W, H]}
    for k, b in (("x", bx), ("y", by)):
        if b:
            out["comb_" + k] = {"spacing_px": round(b[0], 1), "n": len(b[1]),
                                "lines_px": [int(v) for v in b[1]],
                                "score": round(b[2], 3), "min_cov": round(b[3], 3),
                                "cov": b[4]}
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            print(json.dumps(sheet(p)), flush=True)
        except Exception as e:
            print(json.dumps({"file": p, "error": repr(e)}), flush=True)
