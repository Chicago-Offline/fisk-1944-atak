# Deriving the georeference

## The sheets

AMS 1945 reprint of Fisk's 1944 Plate 22. **Polyconic projection.** Meridians converge
~90–104 px over the sheet height, so an affine fit (`gdal_translate -gcp` / `gdalwarp
-order 1`) is structurally wrong. Use `-tps` or `-order 2`.

**Neatline ≠ graticule.** The graticule is inset from the sheet border — on sheet 01,
89°30′ sits ~596 px inside the left neatline and 37°20′ ~1,192 px below the top. Cropping
to the neatline is *not* cropping to the graticule.

The graticule is labelled every **5 minutes** on all four edges.

## What worked (sheet 01)

Shear-accumulator line detection: binarise, then for each candidate tilt, accumulate
dark-pixel coverage along sheared columns. Graticule lines peak sharply; map content
doesn't. Then fit `pos = x0 + k·d` by **exhaustive (pair, divisor) RANSAC** — for every
pair of detected peaks and every divisor m=1…8, score candidate spacing (pj−pi)/m by
inlier weight.

Anchor-on-first-peak least squares **fails**: the first peak is usually the neatline,
which is not on the lattice. RANSAC just drops it as a non-inlier.

Result on sheet 01: 6 meridians, 7 parallels, max residual <7 px. Cross-check —
2,036 px/5′ latitude = 4.54 m/px, 1,618 px/5′ longitude at φ≈37.08° = 4.57 m/px.
0.7 % agreement, so the lattice is real and not an artefact.

## What failed (sheets 02–15) 🔴

Three independent detectors, all wrong the same way:

1. **Shear profile + RANSAC lattice** — fits land on spacing ≈3,150 px, n=4,
   max residual **0.0**. That is the left+right neatline divided by 3.
2. **Collar tick-band** — returns 44–82 "ticks" per edge where ~8 are expected, and the
   two opposite edges of the same sheet disagree (862 vs 1,242 px spacing).
3. **Comb with a spacing prior** — lock spacing to sheet 01's 1,618.4/2,036.1 ±3.5 %,
   search phase only (one free parameter). Best of the three, still wrong: on sheets
   02/05/08 the winning comb puts its **end teeth exactly on the neatlines**
   (coverage 0.75–0.91) with interior teeth at 0.18–0.33.

### Diagnosis

There is no interior graticule signal to lock onto. **Sheets 02–15 almost certainly do
not draw the graticule as full lines across the map** — standard AMS practice is ticks in
the collar plus small crosses at interior intersections. Sheet 01 is the exception, not
the template.

Three profile-based detectors failing identically is the evidence. Stop building more of
them.

### Next approach

Template-match the small graticule crosses and collar ticks, or read all 60 corners
visually and hand-place GCPs. 60 crops, deterministic.

## Tools

| script | what it does |
|---|---|
| `fisk_neatline.py` | PIL; finds the sheet neatline (top/left reliable) |
| `fisk_grid.py` | first attempt, margin-label blobs — weak, superseded |
| `fisk_grid2.py` | shear-accumulator line detection — the good stage 1 |
| `fisk_lattice.py` | (pair, divisor) RANSAC lattice fit + outward extension |
| `fisk_ticks.py` | collar tick detection — **does not work**, kept as a record |
| `fisk_comb.py` | phase-only comb search with sheet-01 spacing prior — **does not work** |
| `make_grg.py` | crop to graticule box → KMZ GroundOverlay |
