#!/usr/bin/env python3
"""Find graticule meridians (and parallels) on an AMS polyconic sheet.

Meridians converge, so a fixed-x column profile smears them out. Instead
accumulate dark-pixel counts along SHEARED columns over a range of tilts and
keep, for each x-intercept, the best tilt. Graticule lines then stand out as
sharp high-coverage peaks.
"""
import sys, json
import numpy as np, cv2
cv2.setNumThreads(4)

def sheared_profile(dark, tilts):
    """dark: HxW uint8. Returns (best_cov[W], best_tilt[W]) at the top row."""
    H, W = dark.shape
    best = np.zeros(W, dtype=np.float32)
    btil = np.zeros(W, dtype=np.int32)
    ys = np.arange(H)
    for t in tilts:
        shifts = np.round(t * ys / float(H - 1)).astype(np.int32)
        acc = np.zeros(W, dtype=np.float32)
        for s in np.unique(shifts):
            rows = dark[shifts == s]
            if rows.size == 0: continue
            acc += np.roll(rows.sum(axis=0).astype(np.float32), -int(s))
        acc /= float(H)
        upd = acc > best
        best[upd] = acc[upd]; btil[upd] = t
    return best, btil

def peaks(cov, tilt, thresh, minsep):
    idx = np.where(cov >= thresh)[0]
    out = []
    for i in sorted(idx, key=lambda i: -cov[i]):
        if all(abs(int(i) - j) >= minsep for j, _, _ in out):
            out.append((int(i), round(float(cov[i]), 3), int(tilt[i])))
    return sorted(out)

def analyse(path, shrink=4, thr=165, maxtilt=160, step=8, peakthr=0.50):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    H, W = im.shape
    sm = cv2.resize(im, (W//shrink, H//shrink), interpolation=cv2.INTER_AREA)
    h, w = sm.shape
    dark = (sm < thr).astype(np.uint8)
    # inset past the neatline / margin
    iy0, iy1 = int(h*0.045), int(h*0.975)
    ix0, ix1 = int(w*0.030), int(w*0.985)
    tl = list(range(-maxtilt//shrink, maxtilt//shrink + 1, max(1, step//shrink)))
    cov, til = sheared_profile(dark[iy0:iy1, :], tl)
    mer = peaks(cov, til, peakthr, 120//shrink)
    covT, tilT = sheared_profile(np.ascontiguousarray(dark[:, ix0:ix1].T), tl)
    par = peaks(covT, tilT, peakthr, 120//shrink)
    return {
        "file": path, "size": [W, H], "shrink": shrink,
        "meridians": [{"x_top": x*shrink, "cov": c, "drift_px": t*shrink} for x, c, t in mer],
        "parallels": [{"y_left": y*shrink, "cov": c, "drift_px": t*shrink} for y, c, t in par],
        "_cov_x": cov, "_cov_y": covT, "_inset": [ix0*shrink, ix1*shrink, iy0*shrink, iy1*shrink],
    }


if __name__ == "__main__":
    print(json.dumps([analyse(p) for p in sys.argv[1:]], indent=2))
