# GRG KMZ Overlays

Download the pre-built KMZs from the
[latest GitHub release](https://github.com/Chicago-Offline/fisk-1944-atak/releases/latest).

15 sheets, ~17–22 MB each, 294 MB for the set.

## Installation (ATAK)

Copy the `.kmz` files to `/sdcard/atak/grg/` on the device, then restart ATAK:

```
adb push fisk1944-plate22-sheet*.kmz /sdcard/atak/grg/
```

They import on launch and appear under **Overlay Manager → Image Overlay → GRG**.
Alternatively use **Import Manager → Local SD** and pick them individually.

## Format

Each KMZ holds one `<GroundOverlay>` with a `gx:LatLonQuad` and a rotated JPEG.
Plate 22 is a river-following strip atlas, so sheets are rotated up to 37.6° off north;
the quad places the image by its four corners, which avoids the transparent-nodata
problem a north-up `<LatLonBox>` would create. See the top-level README.

## Accuracy

Solved from each sheet's own printed collar graticule — 403 hand-read labels, four
fitted neatlines, one affine per sheet. Per-sheet RMS **17–124 m**, worst single
residual ~300 m. **Claim ~100 m, no better.**

Not for navigation. These maps show where the river used to run.

## ⚠️ v0.1.0 is withdrawn

Its sheets 02–15 were misaligned by roughly 9 km. If you installed it, delete those
KMZs before loading v0.2.0.
