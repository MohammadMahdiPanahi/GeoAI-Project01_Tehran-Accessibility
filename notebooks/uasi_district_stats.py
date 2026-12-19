"""
UASI district-level statistics for the Tehran accessibility paper.

Outputs (written to OUT_DIR):
  table7_district_uasi.csv      one row per district (mean, SD, median, min, max, rank,
                                class of mean, % area in each of the 5 classes)
  citywide_class_shares.csv     % of study area per class (check against Figure 5)
  sensitivity_equal_weights.csv (only if CRITERIA_RASTERS is filled in)

Run:  python uasi_district_stats.py
Needs: geopandas rasterio numpy pandas scipy
"""
import os
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.mask import mask
from scipy.stats import spearmanr

# ----------------------------------------------------------------- INPUTS
UASI_RASTER   = r"C:\Users\Hp\Desktop\project1\task6_USAI\tehran_accessibility_USAI\USAI_tehran.tif"        # final weighted UASI raster (continuous, ~3.6-10)
DISTRICTS     = r"C:\Users\Hp\Desktop\project1\task4_hospital\Polygon-Districts (1).geojson"         # 22 district polygons (.gpkg / .shp / .geojson)
DISTRICT_FIELD = "name:en"                  # column holding the district name/number
OUT_DIR = r"C:\Users\Hp\Desktop\project1\task6_USAI\uasi_outputs"
# class breaks used for the final map (upper-inclusive, as in ArcGIS manual breaks)
BREAKS  = [6.5, 7.7, 8.5, 9.1]           # 5 classes: <=6.5, <=7.7, <=8.5, <=9.1, >9.1
CLASSES = ["very poor", "poor", "moderate", "good", "very good"]

# OPTIONAL sensitivity check (leave as {} to skip).
# Give the 9 reclassified (1-10) criterion rasters, same grid/extent as the UASI raster.
CRITERIA_RASTERS = {
    # "Hospitals": "reclass_hospital.tif",
    # "Metro":     "reclass_metro.tif",
    # "Schools":   "reclass_school.tif",
    # "Parks":     "reclass_park.tif",
    # "Pharmacies":"reclass_pharmacy.tif",
    # "Fire":      "reclass_fire.tif",
    # "Police":    "reclass_police.tif",
    # "Universities": "reclass_university.tif",
    # "Road":      "reclass_road.tif",
}
WEIGHTS = {"Hospitals": .18, "Metro": .17, "Schools": .15, "Parks": .13, "Pharmacies": .12,
           "Fire": .09, "Police": .07, "Universities": .06, "Road": .03}
# ------------------------------------------------------------------------


def classify(values):
    """0..4 class index, upper-inclusive breaks."""
    return np.digitize(values, BREAKS, right=True)


def zonal(arr_src, nodata, districts, field):
    """Per-district stats from an open raster dataset or (array, transform) handled below."""
    rows = []
    for _, r in districts.iterrows():
        out, _t = mask(arr_src, [r.geometry], crop=True, nodata=nodata, filled=True)
        v = out[0].astype("float64")
        v = v[(v != nodata) & np.isfinite(v)]
        if v.size == 0:
            rows.append({field: r[field], "n_cells": 0})
            continue
        cls = classify(v)
        share = np.bincount(cls, minlength=5) / v.size * 100
        row = {field: r[field], "n_cells": int(v.size),
               "mean": v.mean(), "sd": v.std(ddof=0), "median": np.median(v),
               "min": v.min(), "max": v.max(),
               "class_of_mean": CLASSES[int(classify(np.array([v.mean()]))[0])]}
        for name, s in zip(CLASSES, share):
            row[f"pct_{name.replace(' ', '_')}"] = s
        row["pct_poor_plus_very_poor"] = share[0] + share[1]
        rows.append(row)
    df = pd.DataFrame(rows)
    df["rank"] = df["mean"].rank(ascending=False, method="min").astype("Int64")
    return df


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    src = rasterio.open(UASI_RASTER)
    if src.crs is None or src.crs.is_geographic:
        raise SystemExit("UASI raster must be in a projected CRS (expected EPSG:32639).")
    nodata = src.nodata if src.nodata is not None else -9999.0
    print(f"Raster CRS: {src.crs} | cell size: {src.res} | nodata: {src.nodata}")

    d = gpd.read_file(DISTRICTS).to_crs(src.crs)
    if d[DISTRICT_FIELD].duplicated().any():
        raise SystemExit(f"'{DISTRICT_FIELD}' has duplicates; choose a unique column.")
    print(f"{len(d)} districts read (expected 22).")

    # ---- table 7: district statistics
    t = zonal(src, nodata, d, DISTRICT_FIELD)
    t["district_no"] = t[DISTRICT_FIELD].astype(str).str.extract(r"(\d+)")[0].astype(float)
    t = t.sort_values("rank")
    t.round(3).to_csv(f"{OUT_DIR}/table7_district_uasi.csv", index=False)

    # ---- citywide class shares (compare with Figure 5: 36.4 / 31.2 / 18.6 / 10.3 / 3.5)
    full = src.read(1).astype("float64")
    full = full[(full != nodata) & np.isfinite(full)]
    cshare = np.bincount(classify(full), minlength=5) / full.size * 100
    city = pd.DataFrame({"class": CLASSES, "pct_area": cshare.round(1)})
    city.to_csv(f"{OUT_DIR}/citywide_class_shares.csv", index=False)

    # ---- console summary to paste back
    print("\n=== CITYWIDE ===")
    print(f"min {full.min():.2f} | max {full.max():.2f} | mean {full.mean():.2f} | median {np.median(full):.2f}")
    print(city.to_string(index=False))
    print("\n=== DISTRICTS (ranked) ===")
    cols = [DISTRICT_FIELD, "rank", "mean", "sd", "min", "max", "class_of_mean", "pct_poor_plus_very_poor"]
    print(t[cols].round(2).to_string(index=False))
    print("\nDistricts per class of mean:")
    print(t["class_of_mean"].value_counts().reindex(CLASSES[::-1]).fillna(0).astype(int).to_string())
    print(f"\nHighest SD districts: {', '.join(t.nlargest(3, 'sd')[DISTRICT_FIELD].astype(str))}")

    # ---- optional: equal-weight sensitivity
    if CRITERIA_RASTERS:
        arrs = {}
        for k, p in CRITERIA_RASTERS.items():
            with rasterio.open(p) as s:
                if s.shape != src.shape or s.transform != src.transform:
                    raise SystemExit(f"{p} is not on the same grid as the UASI raster.")
                a = s.read(1).astype("float64")
                a[a == s.nodata] = np.nan
                arrs[k] = a
        base = sum(WEIGHTS[k] * arrs[k] for k in arrs)
        ref = src.read(1).astype("float64"); ref[ref == nodata] = np.nan
        print(f"\nCheck: max |recomputed UASI - given UASI| = {np.nanmax(np.abs(base - ref)):.3f} (should be ~0)")
        eq = sum(arrs.values()) / len(arrs)

        meta = src.meta.copy(); meta.update(dtype="float32", nodata=-9999.0)
        tmp = f"{OUT_DIR}/_equal_weights.tif"
        with rasterio.open(tmp, "w", **meta) as dst:
            dst.write(np.where(np.isnan(eq), -9999.0, eq).astype("float32"), 1)
        with rasterio.open(tmp) as s2:
            te = zonal(s2, -9999.0, d, DISTRICT_FIELD)
        m = t[[DISTRICT_FIELD, "mean", "rank"]].merge(
            te[[DISTRICT_FIELD, "mean", "rank"]], on=DISTRICT_FIELD, suffixes=("_weighted", "_equal"))
        rho, p = spearmanr(m["mean_weighted"], m["mean_equal"])
        m.round(3).to_csv(f"{OUT_DIR}/sensitivity_equal_weights.csv", index=False)
        print(f"Equal-weight scenario: Spearman rho = {rho:.3f} (p = {p:.3g}); "
              f"max rank shift = {int((m['rank_weighted'] - m['rank_equal']).abs().max())}")
        os.remove(tmp)

    src.close()


if __name__ == "__main__":
    main()
