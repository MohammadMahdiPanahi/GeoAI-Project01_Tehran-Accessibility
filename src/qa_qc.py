import geopandas as gpd
import os
from datetime import datetime

from config import DATA_DIR, OUTPUT_DIR

from checks.geometry_check import check_geometry
from checks.crs_check import check_crs
from checks.duplicate_check import check_duplicates
from checks.missing_check import check_missing
from checks.attribute_check import check_attributes


def analyze_layer(filepath, layer_name):
    print(f"\n{'=' * 60}")
    print(f"Layer: {layer_name}")
    print(f"{'=' * 60}")

    try:
        gdf = gpd.read_file(filepath)
    except Exception as e:
        print(f"   Error loading file: {e}")
        return None

    print(f"Features: {len(gdf)}")
    print(f"Columns: {len(gdf.columns)}")

    crs_info = check_crs(gdf)
    print(f"\nCRS:")
    print(f"   - Value: {crs_info['crs']}")
    print(f"   - EPSG: {crs_info['epsg']}")
    print(f"   - Geographic: {crs_info['is_geographic']}")
    print(f"   - Projected: {crs_info['is_projected']}")

    geom_info = check_geometry(gdf)
    print(f"\nGeometry:")
    print(f"   - Total: {geom_info['total']}")
    print(f"   - Empty: {geom_info['empty']}")
    print(f"   - Null: {geom_info['null']}")
    print(f"   - Invalid: {geom_info['invalid']}")
    print(f"   - Types: {geom_info['geom_types']}")

    dup_info = check_duplicates(gdf)
    print(f"\nDuplicates:")
    print(f"   - Geometry duplicates: {dup_info['geom_duplicates']}")
    print(f"   - Full duplicates: {dup_info['full_duplicates']}")

    missing = check_missing(gdf)
    if missing:
        print(f"\nMissing values:")
        for col, cnt in missing.items():
            pct = (cnt / len(gdf)) * 100
            print(f"   - {col}: {cnt} ({pct:.1f}%)")
    else:
        print(f"\nNo missing values")

    return {
        "layer": layer_name,
        "filepath": filepath,
        "feature_count": len(gdf),
        "crs": crs_info,
        "geometry": geom_info,
        "duplicates": dup_info,
        "missing": missing,
        "attributes": check_attributes(gdf),
    }


def main():
    print("\n" + "=" * 60)
    print("QA/QC - Vector Data Quality Analysis")
    print("=" * 60)

    results = []

    for subfolder in os.listdir(DATA_DIR):
        subfolder_path = os.path.join(DATA_DIR, subfolder)
        if not os.path.isdir(subfolder_path):
            continue

        print(f"\n\n{'#' * 60}")
        print(f"# Folder: {subfolder}")
        print(f"{'#' * 60}")

        for filename in os.listdir(subfolder_path):
            if filename.endswith(".geojson"):
                filepath = os.path.join(subfolder_path, filename)
                layer_name = f"{subfolder}/{filename}"
                result = analyze_layer(filepath, layer_name)
                if result:
                    results.append(result)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report_path = os.path.join(OUTPUT_DIR, "qa_qc_summary.txt")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"QA/QC Report\n")
        f.write(f"Generated: {datetime.now()}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Layers analyzed: {len(results)}\n\n")

        for r in results:
            f.write(f"\n{'=' * 60}\n")
            f.write(f"Layer: {r['layer']}\n")
            f.write(f"Features: {r['feature_count']}\n")
            f.write(f"CRS EPSG: {r['crs']['epsg']}\n")
            f.write(f"Invalid geometries: {r['geometry']['invalid']}\n")
            f.write(f"Duplicate geometries: {r['duplicates']['geom_duplicates']}\n")
            f.write(f"Missing values: {r['missing']}\n")

    print(f"\n\n{'=' * 60}")
    print(f"Analysis complete")
    print(f"Report saved: {report_path}")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()