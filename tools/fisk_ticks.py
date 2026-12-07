#!/usr/bin/env python3
"""Graticule registration from NEATLINE TICK MARKS, not full lines.

Full-line detection (fisk_grid2) only worked on sheet 1: on most Plate 22
sheets the graticule is overprinted by dense meander-scroll colour and never
reaches a 50% dark-coverage column. The tick marks where the graticule crosses
the neatline, however, sit in a clean white collar and are trivially separable.

Per edge: locate the neatline, take a thin band just inside it, build a
1-D dark-fraction profile along the edge, peak-pick, then lattice-fit.
"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, "/Users/muehlbucks/.openclaw/workspace/agents/chioff/staging/fisk-1944")
from fisk_lattice import fit_lattice
cv2.setNumThreads(4)

SHRINK = 4


def neatline(dark, axis):
    """Strongest long dark line near each end of <axis>. Returns (lo, hi) px."""
    prof = dark.mean(axis=1 - axis)
    n = len(prof)
    edge = int(n * 0.12)
    lo = int(np.argmax(prof[:edge]))
    hi = int(n - edge + np.argmax(prof[n - edge:]))
    return lo, hi


def ticks(dark, lo, hi, axis, band=(3, 14), minsep=25, thr=0.45):
    """Dark-fraction profile in a band just inside each neatline."""
    out = {}
    for name, base_, sign in (("lo", lo, +1), ("hi", hi, -1)):
        a, b = base_ + sign * band[0], base_ + sign * band[1]
        s0, s1 = min(a, b), max(a, b)
        strip = dark[s0:s1, :] if axis == 0 else dark[:, s0:s1]
        prof = strip.mean(axis=axis)
        idx = np.where(prof >= thr)[0]
        pk = []
        for i in sorted(idx, key=lambda i: -prof[i]):
            if all(abs(int(i) - j) >= minsep for j, _ in pk):
                pk.append((int(i), round(float(prof[i]), 3)))
        out[name] = sorted(pk)
    return out


def sheet(path):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    H, W = im.shape
    sm = cv2.resize(im, (W // SHRINK, H // SHRINK), interpolation=cv2.INTER_AREA)
    dark = (sm < 150).astype(np.float32)
    h, w = sm.shape
    ytop, ybot = neatline(dark, 0)
    xlef, xrig = neatline(dark, 1)
    tx = ticks(dark, ytop, ybot, 0)   # vertical graticule -> ticks along x
    ty = ticks(dark, xlef, xrig, 1)   # horizontal graticule -> ticks along y
    res = {"file": path.split("/")[-1], "size": [W, H],
           "neatline_px": {"x0": xlef * SHRINK, "x1": xrig * SHRINK,
                           "y0": ytop * SHRINK, "y1": ybot * SHRINK}}
    for key, tt, span in (("x", tx, w), ("y", ty, h)):
        for side in ("lo", "hi"):
            pk = tt[side]
            res[f"ticks_{key}_{side}"] = [(p * SHRINK, c) for p, c in pk]
            lat = fit_lattice([p for p, _ in pk], [c for _, c in pk], span,
                              dmin_frac=0.08, dmax_frac=0.40)
            if lat:
                lat["spacing_px"] = round(lat["spacing_px"] * SHRINK, 1)
                lat["lines_px"] = [round(v * SHRINK, 1) for v in lat["lines_px"]]
                lat["max_resid_px"] = round(lat["max_resid_px"] * SHRINK, 1)
                lat.pop("rejected_px", None)
            res[f"lattice_{key}_{side}"] = lat
    return res


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            print(json.dumps(sheet(p)), flush=True)
        except Exception as e:
            print(json.dumps({"file": p, "error": repr(e)}), flush=True)
