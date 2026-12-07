# Fisk 1944 — Mississippi River Meander Belt → ATAK

Harold N. Fisk's 1944 *Geological Investigation of the Alluvial Valley of the Lower
Mississippi River* (USACE Mississippi River Commission), **Plate 22 — "Ancient Courses,
Mississippi River Meander Belt"** — the famous colour-banded meander maps — packaged as
ATAK map overlays.

**15 sheets, Cape Girardeau MO → Donaldsonville LA.**

![Fisk Plate 22 sheets loaded as GRGs in ATAK over the lower river](docs/img/atak-plate22-v2.jpg)

*Sheet 15 and its neighbours rendered in ATAK CIV as `gx:LatLonQuad` GroundOverlays,
over the Donaldsonville LA reach. The sheets are rotated to the meander-belt axis, as
printed — they are not north-up — and abut along their neatlines without seams.*

## Status

| | |
|---|---|
| Source sheets acquired | ✅ 15/15, Wikimedia Commons, ~9,950 × 14,300 px each (316 MB) |
| Georeference solved | ✅ **15/15**, from the printed collar graticule |
| GRG KMZ GroundOverlays | ✅ **[v0.2.0](https://github.com/Chicago-Offline/fisk-1944-atak/releases/tag/v0.2.0)** — 15 sheets, 294 MB |
| Verified in ATAK CIV | ✅ 2026-12-07, Android emulator |
| mbtiles z6–z15 tileset | ⬜ not started |

> **[v0.1.0 is withdrawn.](https://github.com/Chicago-Offline/fisk-1944-atak/releases/tag/v0.1.0)**
> Its sheets 02–15 were misaligned by roughly 9 km. Delete them. See
> [What went wrong in v0.1.0](#what-went-wrong-in-v010).

## Install

Drop the KMZs in `/sdcard/atak/grg/` on the device and restart ATAK; they import
automatically. Or use **Import Manager → Local SD** and pick them individually.

```
adb push fisk1944-plate22-sheet*.kmz /sdcard/atak/grg/
```

Each sheet is ~17–22 MB, 294 MB for the set.

## What's in the box

```
atak/grg/      install notes — the KMZs themselves are release assets, not in git
tools/         georeferencing pipeline (Python + GDAL + OpenCV)
docs/          how the georeference was derived, and where it broke the first time
```

## Accuracy

**~100 m.** Per-sheet RMS residual against the printed graticule runs **17–124 m**
(median ≈ 65 m); the worst single label residual across all 15 sheets is ~300 m. The
error is dominated by where the centroid of a printed label box falls relative to the
graticule line it annotates — 100 m is 22 px on these scans — and it is distributed,
not outlier-driven.

Do not claim better than 100 m from this product.

**Not for navigation.** These maps show where the river *used to* run, not where it
runs today.

## The sheets are rotated — that is the whole problem

Plate 22 is a **river-following strip atlas**. Each sheet is laid out along the local
meander-belt axis, not to north. Measured rotation of the printed graticule, per sheet:

| sheet | rotation | sheet | rotation | sheet | rotation |
|---|---|---|---|---|---|
| 01 | +0.30° | 06 | −34.67° | 11 | −17.82° |
| 02 | −19.59° | 07 | −34.24° | 12 | −19.00° |
| 03 | −20.66° | 08 | −8.02° | 13 | −20.32° |
| 04 | −26.11° | 09 | −0.31° | 14 | +37.51° |
| 05 | −26.20° | 10 | +9.32° | 15 | +36.68° |

Only sheets 01 and 09 are near north-up. That is exactly why sheet 01 looked fine in
v0.1.0 and seeded a wrong generalisation onto the other fourteen.

A consequence worth stating, because it cost a day: **a sheet's collar does not carry
one family of labels.** Because the graticule is oblique, a parallel that enters through
the left neatline exits through the bottom and is labelled there. Every collar carries a
mix of latitude and longitude labels plus imprint text. Classify labels by *value*, not
by which edge they sit on.

## How the georeference was derived

1. **Find the label boxes.** Connected-component text grouping in all four collar strips
   (250 px deep), ≥3 components, gap ≤75 px, box 45–330 × 18–120 px, deduped by 60 px
   centre proximity. 403 label boxes across the 15 sheets.
2. **Read every one by eye** from montages and classify by value — 89–92 is longitude,
   29–38 is latitude, and on this plate the ranges do not overlap. No edge-family
   assumption.
3. **Fit the four neatlines as explicit lines.** Every 40 px along each edge, walk inward
   from 90 px outside the known border and take the first run of 3 consecutive pixels
   below 150; least-squares fit `y = mx + c` (top/bottom) or `x = my + c` (left/right),
   iteratively rejecting residuals over max(4 px, 3σ). 150–338 inliers per edge,
   **RMS 0.85–9.1 px**. `m_left ≈ −m_top` on every sheet, confirming rigid rotation.
4. **Project each label centroid onto its own edge's fitted line**, then solve
   `lon = a + bx + cy` and `lat = d + ex + fy` independently by least squares.

That affine is set directly as the sheet's transform. No TPS, no rubber-sheeting.

### Validation — four independent checks

* **Split-half agreement.** Longitude and latitude are fitted from two *disjoint* label
  sets, so their implied rotations are independent. They agree to |Δ| ≤ 0.20°, median
  0.06°, on all 15 sheets.
* **Uniform sheet geometry.** Ground width comes out 42.7–43.1 km on all 15 (0.9 %
  spread) and height 62.0–62.5 km on twelve. The three outliers — sheets 04, 06, 08 at
  65.4–66.2 km — are exactly the three scans that are physically taller in pixels
  (14,357 / 14,435 / 14,543 vs ~13,650); the pixel ratio predicts their heights to
  better than 0.5 %. Scale lands at 4.52–4.57 m/px throughout.
* **Shared edges.** Where consecutive sheets share a neatline (01→02, 04→05, 09→10,
  11→12, 12→13, 14→15) the shared corners agree to between **5 m and 1.0 km**.
  Centroids track the river from Cairo (89.28 W / 37.09 N) to below Baton Rouge
  (91.16 W / 30.26 N). Sheets 13 and 14 do *not* share an edge — they overlap across a
  ~58° heading change at the Old River / Angola swing. Both were verified individually.
* **Independent vector overlay.** The nbqs `f1944_wgs84` 1944-channel polygon,
  rasterised over the warped sheets, tracks the channel drawn on the plate bend for bend
  with no visible shift, rotation or scale error. Toponym spot-checks on sheet 09
  ("WORTHINGTON TOWHEAD", "ISLAND NO 87/88", "LONGWOOD LDG", the ARK|MISS state line,
  Washington County) all land correctly.

The channel vector is a **check only, never a GCP source.** Using it as a source is what
broke v0.1.0.

## Packaging

Each sheet ships as a KMZ containing one `<GroundOverlay>` with a **`gx:LatLonQuad`**
and a rotated JPEG, rather than a north-up image in a `<LatLonBox>`.

This matters. A north-up warp of a sheet rotated 37° leaves enormous triangular nodata
corners, and those corners have to be transparent or they blanket the neighbouring
sheets. Two ways to do that both fail:

* **JPEG** has no alpha at all — v0.1.0's failure mode would have been solid black
  collars.
* **8-bit palette PNG with a `tRNS` chunk** — the obvious way to keep files near 15 MB —
  is silently ignored by ATAK's GroundOverlay decoder, which paints those pixels black.
  Confirmed on device.
* A real **RGBA PNG** works, but costs 3.2× the file size (~47 MB/sheet, ~1 GB for the
  set).

`gx:LatLonQuad` removes the problem instead of paying for it: the image is the map
quadrilateral, perspective-warped from the four neatline corners (inset 14 px), so
**there is no nodata region in the image at all.** No alpha needed, JPEG is fine, and the
set is 294 MB. ATAK honours the quad — verified against its own `GRGs2.sqlite` catalog,
where the recorded hull matches the computed corner coordinates on 15/15 sheets.

## Native resolution

Graticule measurement gives **4.52–4.57 m/px** across all 15 sheets. That is **~z15**
native. Don't build tiles past z15; you are only inventing pixels.

## What went wrong in v0.1.0

The v0.1.0 KMZs were TPS-warped (`gdalwarp -tps`) against 366–791 GCPs per sheet,
sampled from an independently-georeferenced 1944 channel polygon
([nbqs/Fisk_MississippiRiver_shapefiles](https://github.com/nbqs/Fisk_MississippiRiver_shapefiles)).
But the per-sheet lon/lat window those GCPs were projected through — the `SHEET_BOXES`
table — was itself *derived from that same vector's data extent*. GCP source and output
frame came from one guess, so the fit converged on a self-consistent but geographically
wrong answer. **Low TPS residuals proved nothing about absolute position.**

Two further modelling errors compounded it:

* Sheets were assumed to span 25 arcmin of longitude. They do not.
* Every sheet was assumed north-up and axis-aligned, seeded from sheet 01's margin
  fractions. As the rotation table above shows, this is true of sheet 01 and almost
  nothing else. This was the fatal error.

Sheet 01 was unaffected and validated to tens of metres — and that figure was then
shipped as a blanket claim for all 15. It had not been earned.

## Credits

Maps: Harold N. Fisk / U.S. Army Corps of Engineers, Mississippi River Commission, 1944
(AMS 1945 reprint). Sheets from Wikimedia Commons.

Fisk's plates are a **work of the U.S. Government** and are therefore **public domain**.
The widely-shared *relief render* of these maps circulating on social media is a
third-party derivative with no stated licence. **It is not used here.**

Packaging: Chicago Offline.
