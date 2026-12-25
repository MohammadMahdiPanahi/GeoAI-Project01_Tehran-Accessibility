import geopandas as gpd
import os
from shapely.validation import make_valid
from config import DATA_DIR, OUTPUT_DIR

FIXED_DIR = os.path.join(DATA_DIR, "..", "fixed")
TARGET_EPSG = 32639

KEEP_ALWAYS = {"name", "name:fa", "name:en", "name:persian", "full_name", "official_name"}


def fix_geometry(gdf):
    stats = {"before": len(gdf), "empty_removed": 0, "null_removed": 0, "invalid_fixed": 0, "after": 0}
    gdf = gdf[gdf.geometry.notna()]
    stats["null_removed"] = stats["before"] - len(gdf)
    before_empty = len(gdf)
    gdf = gdf[~gdf.geometry.is_empty]
    stats["empty_removed"] = before_empty - len(gdf)
    invalid_mask = ~gdf.geometry.is_valid
    stats["invalid_fixed"] = int(invalid_mask.sum())
    if stats["invalid_fixed"] > 0:
        gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].apply(make_valid)
    stats["after"] = len(gdf)
    return gdf, stats


def remove_duplicates(gdf):
    before = len(gdf)
    gdf = gdf.drop_duplicates(subset="geometry", keep="first")
    after = len(gdf)
    return gdf, {"removed": before - after, "before": before, "after": after}


def clean_attributes(gdf):
    cols_to_drop = []
    for col in gdf.columns:
        if col == "geometry":
            continue
        if col in KEEP_ALWAYS:
            continue
        if gdf[col].isnull().all():
            cols_to_drop.append(col)
            continue
        if col.startswith("@"):
            cols_to_drop.append(col)
            continue
        if col.startswith("name:") and col not in KEEP_ALWAYS:
            cols_to_drop.append(col)
    before = len(gdf.columns)
    gdf = gdf.drop(columns=cols_to_drop, errors="ignore")
    return gdf, {"removed_columns": cols_to_drop, "before": before, "after": len(gdf.columns)}


def reproject(gdf, target_epsg=TARGET_EPSG):
    stats = {"from": gdf.crs.to_epsg() if gdf.crs else None, "to": target_epsg}
    if gdf.crs is None:
        return gdf, stats
    if gdf.crs.to_epsg() == target_epsg:
        return gdf, stats
    gdf = gdf.to_crs(epsg=target_epsg)
    return gdf, stats


def process_layer(filepath, output_path):
    print(f"\nProcessing: {os.path.basename(filepath)}")
    try:
        gdf = gpd.read_file(filepath)
    except Exception as e:
        print(f"   Error: {e}")
        return None
    print(f"   Loaded: {len(gdf)}")
    gdf, geom = fix_geometry(gdf)
    print(f"   Invalid fixed: {geom['invalid_fixed']}")
    gdf, dup = remove_duplicates(gdf)
    print(f"   Duplicates removed: {dup['removed']}")
    gdf, attr = clean_attributes(gdf)
    print(f"   Columns: {attr['before']} -> {attr['after']}")
    gdf, crs = reproject(gdf)
    print(f"   CRS: {crs['from']} -> {crs['to']}")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    gdf.to_file(output_path, driver="GeoJSON")
    print(f"   Saved: {output_path}")
    return {"file": os.path.basename(filepath), "final_count": len(gdf),
            "geometry": geom, "duplicates": dup, "attributes": attr, "crs": crs}


def main():
    print("FIX DATA - Cleaning and Standardization")
    all_stats = []
    for subfolder in os.listdir(DATA_DIR):
        subfolder_path = os.path.join(DATA_DIR, subfolder)
        if not os.path.isdir(subfolder_path):
            continue
        if subfolder in ["label", "backup", "fixed"]:
            continue
        for filename in os.listdir(subfolder_path):
            if not filename.endswith(".geojson"):
                continue
            if "_Raw" in filename or "_backup" in filename:
                continue
            filepath = os.path.join(subfolder_path, filename)
            output_path = os.path.join(FIXED_DIR, subfolder, filename)
            stats = process_layer(filepath, output_path)
            if stats:
                all_stats.append(stats)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report_path = os.path.join(OUTPUT_DIR, "fix_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("FIX REPORT\n" + "=" * 60 + "\n\n")
        for s in all_stats:
            f.write(f"File: {s['file']}\n")
            f.write(f"  Final count: {s['final_count']}\n")
            f.write(f"  CRS: {s['crs']['from']} -> {s['crs']['to']}\n")
            f.write(f"  Invalid fixed: {s['geometry']['invalid_fixed']}\n")
            f.write(f"  Duplicates removed: {s['duplicates']['removed']}\n")
            f.write(f"  Columns: {s['attributes']['before']} -> {s['attributes']['after']}\n\n")
    print(f"\nCOMPLETE | Report: {report_path} | Data: {FIXED_DIR}")


if __name__ == "__main__":
    main()