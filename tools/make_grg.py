#!/usr/bin/env python3
"""Crop a Fisk Plate 22 sheet to its graticule box and emit an ATAK GRG KMZ.

Axis-aligned LatLonBox cannot absorb polyconic meridian convergence (~90-104 px
over sheet height), so this is the ROUGH product: expect ~200 m error. The
good product is gdalwarp -tps -> mbtiles.
"""
import sys, os, json, zipfile, subprocess, shutil

def dms(d, m):
    return d + m / 60.0

SHEETS = {
    # sheet: (x0,y0,x1,y1 graticule box px, west, east, north, south)
    1: dict(box=(592, 1198, 8684, 13416),
            west=-dms(89, 30), east=-dms(89, 5),
            north=dms(37, 20), south=dms(36, 50)),
}

def build(n, src, outdir, maxw=4096, quality=88):
    s = SHEETS[n]
    x0, y0, x1, y1 = s["box"]
    os.makedirs(outdir, exist_ok=True)
    stem = f"fisk1944-plate22-sheet{n:02d}"
    jpg = os.path.join(outdir, stem + ".jpg")
    sub = ["gdal_translate", "-q", "-srcwin", str(x0), str(y0), str(x1-x0), str(y1-y0),
           "-outsize", str(maxw), "0", "-co", f"QUALITY={quality}", "-of", "JPEG", src, jpg]
    subprocess.run(sub, check=True)
    kml = f'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Fisk 1944 Plate 22 Sheet {n:02d}</name>
    <description>Harold N. Fisk, Geological Investigation of the Alluvial Valley of
the Lower Mississippi River (USACE Mississippi River Commission, 1944),
Plate 22 "Ancient Courses, Mississippi River Meander Belt", sheet {n} of 15.
Public domain (US Government work). Rough georeference: graticule-box
GroundOverlay, axis-aligned, expect ~200 m error.</description>
    <GroundOverlay>
      <name>Fisk Plate 22 Sheet {n:02d}</name>
      <color>ccffffff</color>
      <drawOrder>20</drawOrder>
      <Icon><href>{stem}.jpg</href></Icon>
      <LatLonBox>
        <north>{s["north"]:.7f}</north>
        <south>{s["south"]:.7f}</south>
        <east>{s["east"]:.7f}</east>
        <west>{s["west"]:.7f}</west>
        <rotation>0</rotation>
      </LatLonBox>
    </GroundOverlay>
  </Document>
</kml>
'''
    kmz = os.path.join(outdir, stem + ".kmz")
    with zipfile.ZipFile(kmz, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml)
        z.write(jpg, stem + ".jpg")
    os.remove(jpg)
    return kmz, os.path.getsize(kmz)

if __name__ == "__main__":
    src_dir, out = sys.argv[1], sys.argv[2]
    for n in sorted(SHEETS):
        p = f"{src_dir}/fisk-plate22-sheet{n:02d}.jpg"
        kmz, sz = build(n, p, out)
        print(f"{kmz}  {sz/1e6:.1f} MB")
