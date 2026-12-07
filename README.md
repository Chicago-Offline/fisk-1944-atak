# Fisk 1944 — Mississippi River Meander Belt → ATAK

Harold N. Fisk's 1944 *Geological Investigation of the Alluvial Valley of the Lower
Mississippi River* (USACE Mississippi River Commission), **Plate 22 — "Ancient Courses,
Mississippi River Meander Belt"** — the famous colour-banded meander maps — packaged as
ATAK map overlays.

**15 sheets, Cape Girardeau MO → Donaldsonville LA.**

![Sheet 01 loaded as a GRG in ATAK, over the modern Mississippi near East Prairie MO](docs/img/atak-sheet01.png)

*Sheet 01 rendered in ATAK CIV as a GRG GroundOverlay, 2D top-down, over the
Cairo IL / Birds Point reach. The modern channel on the imagery runs right past
Fisk's banded palaeo-channels — which is the whole point of the map.*

## Status

| | |
|---|---|
| Source sheets acquired | ✅ 15/15, Wikimedia Commons, ~9,950 × 14,300 px each (316 MB) |
| Georeference solved | ✅ all 15 sheets (TPS via channel vector) |
| TPS GRG KMZ GroundOverlays | ✅ **[v0.1.0 release](https://github.com/Chicago-Offline/fisk-1944-atak/releases/tag/v0.1.0)** — 15 sheets, ~8192 px wide |
| mbtiles z6–z15 tileset | ⬜ not started |

## Licensing

Fisk's plates are a **work of the U.S. Government** (USACE Mississippi River Commission,
1944; this printing is the AMS 1945 reprint) and are therefore **public domain**.
Sheets were taken from Wikimedia Commons.

Note: the widely-shared *relief render* of these maps circulating on social media is a
third-party derivative with no stated licence. **It is not used here.**

## What's in the box

```
atak/grg/      KMZ GroundOverlays — drop in /sdcard/atak/GRG/ on the device
tools/         georeferencing pipeline (Python + GDAL)
docs/          how the georeference was derived, and where it broke
```

## Accuracy — read this before you use it

The v0.1.0 KMZs are **TPS-warped** (thin-plate spline, `gdalwarp -tps`), not the original
axis-aligned rough product. Each sheet has 366–791 GCPs derived from an
independently-georeferenced 1944 channel polygon
([nbqs/Fisk_MississippiRiver_shapefiles](https://github.com/nbqs/Fisk_MississippiRiver_shapefiles),
WGS84/UTM15N). The TPS fit absorbs polyconic convergence.

**Expected accuracy: tens of metres.** Validated on sheet 01 by comparing the TPS output
against the RANSAC lattice derived independently from the scan's interior graticule lines.

Not for navigation. These maps show where the river *used to run*, not where it runs today.

## Native resolution

Graticule measurement on sheet 01 gives **4.54 m/px** (latitude) and **4.57 m/px**
(longitude at φ≈37.08°) — 0.7 % agreement. That is **~z15** native. Don't build tiles
past z15; you are only inventing pixels.

## Sheet 01 georeference

Graticule lattice recovered from the scan:

- meridians: `x = 592.2 + k · 1618.4`, k = 0…5 → 89°30′W … 89°05′W
- parallels: `y = 1198.0 + k · 2036.1`, k = 0…6 → 37°20′N … 36°50′N
- max residual: 3.9 px (x), 6.6 px (y)

Crop box `(592, 1198) → (8684, 13416)`, i.e. the graticule box, so adjacent sheets tile
without a seam.

## Credits

Maps: Harold N. Fisk / U.S. Army Corps of Engineers, Mississippi River Commission, 1944.
Packaging: Chicago Offline.
