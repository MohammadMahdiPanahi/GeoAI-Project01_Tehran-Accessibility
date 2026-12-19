# UASI District-Level Statistics – Tehran

This directory contains a Python tool for summarising the **Urban Accessibility to Services Index (UASI)** across Tehran's 22 municipal districts.

The script processes the final UASI raster and district boundaries to calculate district-level statistics, accessibility classes, rankings, and the share of each district belonging to the five accessibility classes.

**Important:** This tool does not generate the UASI raster. The final weighted UASI raster must be created beforehand through the weighted overlay of the reclassified service criteria in GIS.

## Requirements

- Python 3.9 or later
- Required libraries:

```bash
pip install geopandas rasterio numpy pandas scipy
```

## Input Data

| Input | Format | Description |
|---|---|---|
| Final UASI raster | GeoTIFF (`.tif`) | Final weighted UASI raster, with values approximately ranging from 3.6 to 10. |
| District boundaries | GeoJSON, GeoPackage, or Shapefile | Polygons of Tehran's 22 municipal districts, with a unique district identifier. |

**Input requirements:**
- The UASI raster must have a defined projected CRS. The project's expected CRS is `EPSG:32639`.
- District polygons are automatically reprojected to match the raster CRS.
- Raster NoData and non-finite values are excluded from calculations. If no NoData value is defined, `-9999` is assumed.

## Configuration and Execution

Open `uasi_district_stats.py` and update the input and output paths in the `INPUTS` section:

| Variable | Description |
|---|---|
| `UASI_RASTER` | Path to the final weighted UASI raster. |
| `DISTRICTS` | Path to the district boundary layer. |
| `DISTRICT_FIELD` | Field containing district names or identifiers (default: `name:en`). |
| `OUT_DIR` | Output directory, created automatically if it does not exist. |
| `BREAKS` / `CLASSES` | Accessibility-class thresholds and labels. |

Replace the example paths with the actual local paths before execution.

Run the script from a terminal:

```bash
python uasi_district_stats.py
```

## Accessibility Classification

The continuous UASI values are classified using the following thresholds:

| Accessibility Class | UASI Range |
|---|---|
| Very Poor | ≤ 6.5 |
| Poor | > 6.5 and ≤ 7.7 |
| Moderate | > 7.7 and ≤ 8.5 |
| Good | > 8.5 and ≤ 9.1 |
| Very Good | > 9.1 |

These thresholds follow the classification scheme used for the project's final UASI map.

## Analytical Workflow

The script performs the following operations:

1. Validates the input raster and district data.
2. Reprojects district boundaries to the raster CRS.
3. Calculates zonal statistics, including mean, standard deviation, median, minimum, and maximum UASI values.
4. Classifies raster cells and district mean values into five accessibility classes.
5. Calculates the percentage of each district's area within each class.
6. Ranks the 22 districts by mean UASI (rank 1 indicates the highest accessibility).
7. Calculates citywide accessibility-class shares.

## Output Files

All outputs are saved in the directory specified by `OUT_DIR`.

| Output File | Description |
|---|---|
| `table7_district_uasi.csv` | District-level statistics, accessibility classes, rankings, and class-area percentages. |
| `citywide_class_shares.csv` | Percentage of the total valid raster area in each accessibility class. |

The district statistics table contains one row per district, including the number of valid raster cells, statistical measures, mean accessibility class, area percentages for all five classes, combined Poor and Very Poor area share, and district ranking.

The script also prints a summary in the console, including citywide statistics, district rankings, class counts, and the three districts with the highest standard deviation.

## Optional Weight-Sensitivity Analysis

The script also contains an optional function for comparing the original weighted UASI model with an equal-weight scenario. **This analysis was not performed in the present project and is not included in the reported results.** It is retained only as an option for future research.

If users wish to perform it, they must provide all nine reclassified criterion rasters in `CRITERIA_RASTERS`, ensure that they share the same grid and spatial alignment as the UASI raster, and retain the original project weights in the `WEIGHTS` dictionary. The function then recalculates the weighted UASI, generates an equal-weight alternative, and compares district-level results and rankings.

For reproducing this project's results, no additional criterion rasters are required; leave `CRITERIA_RASTERS` empty (`{}`). The standard outputs will be generated without running the optional analysis.

## Validation and Result Checks

After execution, check that:

- The district statistics table contains **22 rows**.
- The console confirms that 22 districts have been processed.
- Citywide accessibility-class shares are approximately:

| Class | Expected Area Share |
|---|---:|
| Very Poor | 3.5% |
| Poor | 10.3% |
| Moderate | 18.6% |
| Good | 31.2% |
| Very Good | 36.4% |

- District mean UASI classifications correspond to the project map: 9 Very Good, 8 Good, 4 Moderate, 1 Poor, and 0 Very Poor.
- Citywide UASI values fall approximately within the range of 3.6–10.

Small differences may occur if the input raster or district boundaries differ from those used in the original analysis.

## Limitations

- Results depend on the raster resolution, approximately 27 m in this project, and the raster cells selected within each district polygon.
- District mean values may conceal internal spatial variation; standard deviations and class-area percentages should also be considered.
- Accessibility thresholds are manually defined, while criterion weights are expert-defined.
- Citywide class shares are calculated from all valid UASI raster cells, not exclusively from cells within the 22 district polygons.
