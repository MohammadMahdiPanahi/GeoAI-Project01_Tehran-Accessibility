import geopandas as gpd
import os
from config import DATA_DIR, OUTPUT_DIR

FIXED_DIR = os.path.join(DATA_DIR, "..", "fixed")

KEEP_ALWAYS = {"name", "name:fa", "name:en", "name:persian"}


def remove_missing_columns(gdf):
    cols_to_drop = []
    for col in gdf.columns:
        if col == "geometry":
            continue
        if col in KEEP_ALWAYS:
            continue
        if gdf[col].isnull().any():
            cols_to_drop.append(col)
    gdf = gdf.drop(columns=cols_to_drop, errors="ignore")
    return gdf, cols_to_drop


def process_layer(filepath, output_path):
    print(f"\nProcessing: {os.path.basename(filepath)}")
    try:
        gdf = gpd.read_file(filepath)
    except Exception as e:
        print(f"   Error: {e}")
        return None

    before_cols = len(gdf.columns)
    before_features = len(gdf)

    gdf, dropped = remove_missing_columns(gdf)

    after_cols = len(gdf.columns)

    print(f"   Features: {before_features}")
    print(f"   Columns: {before_cols} -> {after_cols}")
    print(f"   Dropped: {len(dropped)}")
    print(f"   Kept: {[c for c in gdf.columns if c != 'geometry']}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    gdf.to_file(output_path, driver="GeoJSON")
    print(f"   Saved: {output_path}")

    return {
        "file": os.path.basename(filepath),
        "features": before_features,
        "columns_before": before_cols,
        "columns_after": after_cols,
        "dropped_columns": dropped,
        "kept_columns": [c for c in gdf.columns if c != "geometry"],
    }


def main():
    print("CLEAN ALL MISSING VALUES")
    print("=" * 60)

    all_stats = []

    for subfolder in os.listdir(FIXED_DIR):
        subfolder_path = os.path.join(FIXED_DIR, subfolder)
        if not os.path.isdir(subfolder_path):
            continue

        for filename in os.listdir(subfolder_path):
            if not filename.endswith(".geojson"):
                continue

            filepath = os.path.join(subfolder_path, filename)
            output_path = os.path.join(FIXED_DIR, subfolder, filename)

            stats = process_layer(filepath, output_path)
            if stats:
                all_stats.append(stats)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report_path = os.path.join(OUTPUT_DIR, "clean_all_missing_report.txt")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("CLEAN ALL MISSING VALUES REPORT\n")
        f.write("=" * 60 + "\n\n")
        for s in all_stats:
            f.write(f"File: {s['file']}\n")
            f.write(f"  Features: {s['features']}\n")
            f.write(f"  Columns: {s['columns_before']} -> {s['columns_after']}\n")
            f.write(f"  Kept: {s['kept_columns']}\n")
            f.write(f"  Dropped: {s['dropped_columns']}\n\n")

    print(f"\n{'=' * 60}")
    print(f"COMPLETE | Report: {report_path}")


if __name__ == "__main__":
    main()