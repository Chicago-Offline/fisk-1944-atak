#!/usr/bin/env python3
"""Locate the labelled graticule lines on an AMS/Fisk Plate 22 sheet.

Strategy: the paper margin outside the neatline is clean except for the
coordinate labels. Find label blobs in the margin -> approximate meridian /
parallel positions -> refine each by hunting the strongest long straight line
inside the map within a small window.
"""
import sys, json
import numpy as np, cv2

cv2.setNumThreads(4)

def load(path, shrink=4):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if im is None: raise SystemExit("cannot read " + path)
    H, W = im.shape
    sm = cv2.resize(im, (W//shrink, H//shrink), interpolation=cv2.INTER_AREA)
    return im, sm, shrink, W, H

def neatline(sm):
    """Outermost long dark line on each side."""
    h, w = sm.shape
    dark = (sm < 150).astype(np.uint8)
    # thicken so hairlines survive
    dark = cv2.dilate(dark, np.ones((3,3), np.uint8))
    rows = dark.sum(axis=1) / float(w)
    cols = dark.sum(axis=0) / float(h)
    def outer(prof, lo, hi, thr, rev=False):
        rng = range(hi-1, lo-1, -1) if rev else range(lo, hi)
        best, bi = -1, None
        for i in rng:
            if prof[i] >= thr:
                return i
            if prof[i] > best: best, bi = prof[i], i
        return bi
    return {
        "top":    int(outer(rows, 0, h//5, 0.70)),
        "bottom": int(outer(rows, h-h//5, h, 0.55, rev=True)),
        "left":   int(outer(cols, 0, w//5, 0.70)),
        "right":  int(outer(cols, w-w//5, w, 0.45, rev=True)),
    }

def label_positions(sm, band, axis):
    """Cluster dark text blobs in a clean margin band.
    axis='x' -> return centroid x's (meridian labels on top/bottom margin)."""
    y0, y1, x0, x1 = band
    roi = sm[y0:y1, x0:x1]
    if roi.size == 0: return []
    bw = (roi < 160).astype(np.uint8)
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((3,9) if axis=="x" else (9,3), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(bw, 8)
    pts = []
    for i in range(1, n):
        a = stats[i, cv2.CC_STAT_AREA]
        if a < 25: continue
        pts.append((cent[i][0] + x0, cent[i][1] + y0, a))
    if not pts: return []
    key = 0 if axis == "x" else 1
    pts.sort(key=lambda p: p[key])
    groups, cur = [], [pts[0]]
    gap = 40 if axis == "x" else 25
    for p in pts[1:]:
        if p[key] - cur[-1][key] <= gap: cur.append(p)
        else: groups.append(cur); cur = [p]
    groups.append(cur)
    out = []
    for g in groups:
        wsum = sum(p[2] for p in g)
        if wsum < 200: continue
        c = sum(p[key]*p[2] for p in g) / wsum
        out.append(round(float(c), 1))
    return out

def refine(sm, approx, axis, nl, win=12):
    """Find the strongest long dark line within +/-win of approx."""
    h, w = sm.shape
    dark = (sm < 150).astype(np.uint8)
    if axis == "x":
        y0, y1 = nl["top"]+5, nl["bottom"]-5
        seg = dark[y0:y1, :]
        prof = seg.sum(axis=0) / float(max(1, y1-y0))
    else:
        x0, x1 = nl["left"]+5, nl["right"]-5
        seg = dark[:, x0:x1]
        prof = seg.sum(axis=1) / float(max(1, x1-x0))
    lo, hi = max(0, int(approx)-win), min(len(prof), int(approx)+win+1)
    if lo >= hi: return None, 0.0
    i = int(np.argmax(prof[lo:hi])) + lo
    return i, round(float(prof[i]), 3)

def analyse(path):
    im, sm, sh, W, H = load(path)
    nl = neatline(sm)
    h, w = sm.shape
    mer = label_positions(sm, (0, max(1, nl["top"]-3), 0, w), "x")
    par = label_positions(sm, (0, h, 0, max(1, nl["left"]-3)), "y")
    mer_r = [refine(sm, m, "x", nl) for m in mer]
    par_r = [refine(sm, p, "y", nl) for p in par]
    return {
        "file": path, "size": [W, H], "shrink": sh,
        "neatline_fullpx": {k: v*sh for k, v in nl.items()},
        "meridians": [{"label_x": round(m*sh), "line_x": (r[0]*sh if r[0] is not None else None),
                       "strength": r[1]} for m, r in zip(mer, mer_r)],
        "parallels": [{"label_y": round(p*sh), "line_y": (r[0]*sh if r[0] is not None else None),
                       "strength": r[1]} for p, r in zip(par, par_r)],
    }

if __name__ == "__main__":
    print(json.dumps([analyse(p) for p in sys.argv[1:]], indent=2))
