#!/usr/bin/env python3
"""
make_all_grg.py  –  Fisk 1944 Plate 22, all 15 sheets → GRG KMZs via TPS warp.

Option C: use nbqs/Fisk_MississippiRiver_shapefiles 1944 channel polygon as GCPs.
All heavy I/O in SCRATCH; no /tmp pressure.
"""

import sys, math, zipfile, subprocess
from pathlib import Path
from osgeo import gdal, osr, ogr
gdal.UseExceptions(); ogr.UseExceptions()

SCRATCH  = Path("/Volumes/mapdrive/fisk-scratch")
SRC_DIR  = Path("/Users/muehlbucks/.openclaw/workspace/agents/chioff/staging/fisk-1944/commons")
VEC_UTM  = SCRATCH / "Fisk_shapefiles/historical_MississippiRiver/1944/meandermiss_fisk_1944.shp"
OUT_DIR  = Path("/Users/muehlbucks/.openclaw/workspace/agents/chioff/staging/fisk-1944/out/grg_tps")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Graticule boxes: (lon_min, lat_max, lon_max, lat_min) ──────────────────
# Each sheet 25'lon × 30'lat, derived from vector data extent + 5'-grid snap.
SHEET_BOXES = {
     1: (-89.5000, 37.3333333, -89.0833333, 36.8333333),
     2: (-89.6667, 36.8333333, -89.2500000, 36.3333333),
     3: (-89.8333, 36.3333333, -89.4166667, 35.8333333),
     4: (-90.1667, 35.8333333, -89.7500000, 35.3333333),
     5: (-90.4167, 35.3333333, -90.0000000, 34.8333333),
     6: (-90.8333, 34.8333333, -90.4166667, 34.3333333),
     7: (-91.1667, 34.3333333, -90.7500000, 33.8333333),
     8: (-91.2500, 33.8333333, -90.8333333, 33.3333333),
     9: (-91.2500, 33.3333333, -90.8333333, 32.8333333),
    10: (-91.2500, 32.8333333, -90.8333333, 32.3333333),
    11: (-91.4167, 32.3333333, -91.0000000, 31.8333333),
    12: (-91.5833, 31.8333333, -91.1666667, 31.3333333),
    13: (-91.6667, 31.3333333, -91.2500000, 30.8333333),
    14: (-91.6667, 30.8333333, -91.2500000, 30.3333333),
    15: (-91.2500, 30.3333333, -90.8333333, 29.8333333),
}

# ── Sheet 1 pixel-space lattice (from RANSAC, confirmed by vector check) ───
SHEET1_W, SHEET1_H = 9851, 14221
X0, DX, LON0 = 592.2, 1618.4, -89.5000
Y0, DY, LAT0 = 1198.0, 2036.1, 37.3333333
STEP = 5.0 / 60.0
PX_PER_ARCMIN_LON = DX / 5.0   # 323.68
PX_PER_ARCMIN_LAT = DY / 5.0   # 407.22

# Sheet-1 neatline inset as fraction of scan size (used to seed other sheets)
FRAC_X_NW = X0 / SHEET1_W   # 0.0601
FRAC_Y_NW = Y0 / SHEET1_H   # 0.0842


def to_px_sheet1(lon, lat):
    return (X0 + (lon - LON0) / STEP * DX,
            Y0 + (LAT0 - lat) / STEP * DY)


def to_px_other(lon, lat, lon_nw, lat_nw, x_nw, y_nw):
    dlon_arcmin = (lon - lon_nw) * 60.0
    dlat_arcmin = (lat_nw - lat) * 60.0
    return (x_nw + dlon_arcmin * PX_PER_ARCMIN_LON,
            y_nw + dlat_arcmin * PX_PER_ARCMIN_LAT)


def densify(pts, max_gap_arcmin=0.5):
    out = []
    for i in range(len(pts)):
        p1, p2 = pts[i], pts[(i + 1) % len(pts)]
        dl = math.hypot((p2[0]-p1[0])*60, (p2[1]-p1[1])*60)
        n = max(1, int(dl / max_gap_arcmin))
        for j in range(n):
            t = j / n
            out.append((p1[0]+t*(p2[0]-p1[0]), p1[1]+t*(p2[1]-p1[1])))
    return out


def load_vector_wgs84():
    """Reproject the shapefile to WGS84 on scratch disk (once)."""
    out_path = SCRATCH / "f1944_wgs84.shp"
    if not out_path.exists():
        print("Reprojecting vector to WGS84...", flush=True)
        gdal.VectorTranslate(
            str(out_path), str(VEC_UTM),
            dstSRS="EPSG:4326", reproject=True
        )
    ds = ogr.Open(str(out_path))
    lyr = ds.GetLayer()
    feat = lyr.GetNextFeature()
    geom = feat.GetGeometryRef()
    ring = geom.GetGeometryRef(0)
    return [(ring.GetPoint(i)[0], ring.GetPoint(i)[1])
            for i in range(ring.GetPointCount())]


def make_gcps(sn, all_pts, scan_w, scan_h):
    lon_min, lat_max, lon_max, lat_min = SHEET_BOXES[sn]
    buf = 0.03
    band = [(lon, lat) for lon, lat in all_pts
            if lon_min-buf <= lon <= lon_max+buf
            and lat_min-buf <= lat <= lat_max+buf]
    if not band:
        return []
    band = densify(band, 0.5)

    srs = osr.SpatialReference(); srs.ImportFromEPSG(4326)
    gcps = []
    if sn == 1:
        for lon, lat in band:
            px, py = to_px_sheet1(lon, lat)
            if 0 <= px <= scan_w and 0 <= py <= scan_h:
                gcps.append(gdal.GCP(lon, lat, 0, px, py))
    else:
        x_nw = FRAC_X_NW * scan_w
        y_nw = FRAC_Y_NW * scan_h
        for lon, lat in band:
            px, py = to_px_other(lon, lat, lon_min, lat_max, x_nw, y_nw)
            if 0 <= px <= scan_w and 0 <= py <= scan_h:
                gcps.append(gdal.GCP(lon, lat, 0, px, py))
    return gcps


def process_sheet(sn, all_pts):
    box = SHEET_BOXES[sn]
    lon_min, lat_max, lon_max, lat_min = box
    kmz_out = OUT_DIR / f"fisk1944-plate22-sheet{sn:02d}.kmz"

    src_path = SRC_DIR / f"fisk-plate22-sheet{sn:02d}.jpg"
    if not src_path.exists():
        print(f"  SKIP: {src_path.name} not found", flush=True)
        return None

    src_ds = gdal.Open(str(src_path))
    W, H = src_ds.RasterXSize, src_ds.RasterYSize
    print(f"  scan: {W}×{H}", flush=True)

    gcps = make_gcps(sn, all_pts, W, H)
    print(f"  GCPs: {len(gcps)}", flush=True)
    if len(gcps) < 15:
        print(f"  SKIP: too few GCPs", flush=True)
        return None

    srs_wkt = osr.SpatialReference(); srs_wkt.ImportFromEPSG(4326)
    src_ds.SetGCPs(gcps, srs_wkt.ExportToWkt())

    # Warp via TPS to scratch TIFF
    warp_tif = SCRATCH / f"sheet{sn:02d}_warp.tif"
    wds = gdal.Warp(
        str(warp_tif), src_ds,
        tps=True,
        dstSRS="EPSG:4326",
        outputBounds=(lon_min, lat_min, lon_max, lat_max),
        width=8192, height=0,
        resampleAlg="lanczos",
        creationOptions=["COMPRESS=JPEG", "JPEG_QUALITY=88", "TILED=YES"],
    )
    if wds is None:
        print(f"  WARP FAILED", flush=True)
        return None
    print(f"  warped: {wds.RasterXSize}×{wds.RasterYSize}  {warp_tif.stat().st_size//1024} KB", flush=True)
    wds.FlushCache(); del wds

    # Compress to plain JPEG for KMZ
    jpg = SCRATCH / f"sheet{sn:02d}.jpg"
    gdal.Translate(str(jpg), str(warp_tif), format="JPEG",
                   creationOptions=["QUALITY=88"])
    warp_tif.unlink()

    kml = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
  <name>Fisk 1944 Plate 22 Sheet {sn:02d}</name>
  <GroundOverlay>
    <name>Fisk 1944 Plate 22 Sheet {sn:02d}</name>
    <Icon><href>fisk1944-plate22-sheet{sn:02d}.jpg</href></Icon>
    <LatLonBox>
      <north>{lat_max}</north><south>{lat_min}</south>
      <east>{lon_max}</east><west>{lon_min}</west>
    </LatLonBox>
  </GroundOverlay>
</Document></kml>"""

    with zipfile.ZipFile(kmz_out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml)
        z.write(str(jpg), f"fisk1944-plate22-sheet{sn:02d}.jpg")
    jpg.unlink()
    print(f"  KMZ: {kmz_out.name}  {kmz_out.stat().st_size//1024} KB", flush=True)
    return kmz_out


if __name__ == "__main__":
    sheets = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else list(range(1, 16))

    print("Loading vector...", flush=True)
    all_pts = load_vector_wgs84()
    print(f"Vector: {len(all_pts)} vertices", flush=True)

    for sn in sheets:
        print(f"\n── Sheet {sn:02d} ──", flush=True)
        try:
            result = process_sheet(sn, all_pts)
            if result:
                print(f"  -> {result}", flush=True)
        except Exception as e:
            import traceback
            print(f"  FAILED: {e}", flush=True)
            traceback.print_exc()

    print("\nDone.", flush=True)
