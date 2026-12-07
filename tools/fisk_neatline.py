#!/usr/bin/env python3
"""Detect the neatline of a Fisk Plate 22 sheet.
v2: min-filter before downscale so the thin border line survives, then pick the
OUTERMOST row/col whose dark coverage exceeds a threshold (content blobs are
dark but not continuous across the whole sheet)."""
import sys, json
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None

def profiles(path, shrink=8, dark=150, minf=5):
    im = Image.open(path).convert("L")
    W, H = im.size
    im = im.filter(ImageFilter.MinFilter(minf))      # dilate dark -> thin lines survive
    sm = im.resize((W//shrink, H//shrink), Image.BILINEAR)
    w, h = sm.size
    px = sm.load()
    rows = [0]*h; cols = [0]*w
    for y in range(h):
        for x in range(w):
            if px[x, y] < dark:
                rows[y] += 1; cols[x] += 1
    return W, H, w, h, rows, cols

def outermost(prof, span, lo, hi, thresh, reverse=False):
    idxs = range(hi-1, lo-1, -1) if reverse else range(lo, hi)
    best = None
    for i in idxs:
        if prof[i] / float(span) >= thresh:
            best = i; break
    return best

def detect(path, shrink=8, thresh=0.75):
    W, H, w, h, rows, cols = profiles(path, shrink)
    res = {}
    res["top"]    = outermost(rows, w, 0, h//5, thresh)
    res["bottom"] = outermost(rows, w, h-h//5, h, thresh, reverse=True)
    res["left"]   = outermost(cols, h, 0, w//5, thresh)
    res["right"]  = outermost(cols, h, w-w//5, w, thresh, reverse=True)
    cov = {}
    for k, v in res.items():
        span = w if k in ("top","bottom") else h
        prof = rows if k in ("top","bottom") else cols
        cov[k] = round(prof[v]/float(span), 3) if v is not None else None
    out = {"path": path, "full": [W, H], "thresh": thresh,
           "neatline_px": {k: (v*shrink if v is not None else None) for k, v in res.items()},
           "coverage": cov}
    n = out["neatline_px"]
    if all(v is not None for v in n.values()):
        out["inner_size"] = [n["right"]-n["left"], n["bottom"]-n["top"]]
    return out

if __name__ == "__main__":
    th = 0.75
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for a in sys.argv[1:]:
        if a.startswith("--thresh="): th = float(a.split("=")[1])
    print(json.dumps([detect(p, thresh=th) for p in args], indent=2))
