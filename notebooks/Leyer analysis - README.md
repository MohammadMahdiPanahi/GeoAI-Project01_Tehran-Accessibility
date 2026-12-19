# Python-Based Reproduction of QGIS Results

## Overview

This directory contains Python scripts developed to reproduce the spatial accessibility analysis originally performed in QGIS. The same analytical workflow is applied consistently to all eight categories of essential urban services across Tehran's 22 municipal districts.

The scripts allow users to independently reproduce the district-level indicators and spatial outputs without manually repeating the analysis in QGIS.

The analytical procedure remains the same for all service categories. Only the input service layer, output folder, and service-specific buffer radius change between runs.

## Requirements

- Python 3.9 or later
- A desktop environment to use the file-selection dialogs
- Required Python libraries:

```bash
pip install geopandas pandas networkx shapely pyogrio openpyxl
```

## Input Data

Each script requires four input datasets:

| Input | Required Format | Description |
|---|---|---|
| District Boundaries | Polygon (GeoJSON, GPKG, or SHP) | The boundaries of Tehran's 22 municipal districts, including a district name or ID field. |
| Service Facilities | Point (GeoJSON, GPKG, or SHP) | Locations of the service facilities being analyzed. |
| Road Network | Line (GeoJSON, GPKG, or SHP) | The prepared road network used for shortest-path calculations. |
| Population Data | CSV or Excel | District-level population data, including district names or IDs and population values. |

**Input requirements:**
- The district layer must contain exactly 22 valid district polygons.
- The service layer must contain valid facility locations. Polygon-based facilities should first be converted to representative points in QGIS.
- The road network must contain valid line geometries.
- All spatial datasets must have a defined Coordinate Reference System (CRS).
- District names or IDs in the population table must correspond to those in the district boundary layer.

All spatial layers are automatically reprojected to **EPSG:32639 (WGS 84 / UTM Zone 39N)** during processing to ensure that distance and area calculations use metric units.

## Buffer Radius Configuration

The buffer radius for each service category follows the thresholds defined in **Section 6-3 (Buffer Threshold Table) of the project report**.

| Service Category | Buffer Radius |
|---|---:|
| Hospitals | 500 m |
| Fire Stations | 1,000 m |
| Pharmacies | 800 m |
| Police Stations | 1,000 m |
| Schools | 800 m |
| Universities | 5,000 m |
| Metro Stations | 500 m |
| Parks and Green Spaces | 1,000 m |

Before running the analysis, set the `BUFFER_M` parameter in the script to the corresponding radius for the selected service category. This ensures that buffer coverage is calculated using the project's predefined accessibility thresholds.

The buffer is used to calculate geographic coverage and does not represent actual travel time or guarantee access to a facility.

## How to Run

1. Install Python and the required libraries listed above.
2. Download or clone the project repository and make sure all required input datasets are available.
3. Open the corresponding Python script.
4. Update the `PROJECT` variable near the beginning of the script to point to the local project directory.
5. Set the `BUFFER_M` parameter according to the service category being analyzed.
6. Run the script:

```bash
python 02_hospital_analysis.py
```

7. If an input file cannot be located automatically, a file-selection window will appear. Select the appropriate district, service, road network, or population dataset.
8. Wait for the processing to finish. The output directory and generated files will be displayed in the console and completion message.

The same procedure is repeated for each service category, using its corresponding input layer and buffer threshold.

## Analytical Workflow

The script performs the following operations:

1. **Data Preparation:** Reads the input datasets, checks their geometries and coordinate reference systems, and reprojects spatial layers to EPSG:32639.
2. **Population Matching:** Joins district-level population data to the corresponding district polygons using district names or identifiers.
3. **Facility Counting:** Counts service facilities located within each municipal district.
4. **Density and Availability:** Calculates facility density per square kilometer and facility availability per 10,000 residents.
5. **Buffer Coverage:** Creates service-specific buffers, merges overlapping buffer areas, and calculates the covered area and coverage percentage within each district.
6. **Euclidean Distance:** Calculates the straight-line distance from each district centroid to the nearest service facility.
7. **Road Network Analysis:** Builds a road network graph, connects district centroids and service facilities to the nearest roads, and applies Dijkstra's algorithm to calculate shortest network distances.
8. **Output Generation:** Exports the calculated indicators, district polygons, shortest-route geometries, and an execution report.

## Outputs

For each service category, the script creates a separate output directory:

```text
outputs/
└── <service>_accessibility/
    ├── <service>_accessibility.csv
    ├── <service>_accessibility.gpkg
    ├── <service>_shortest_routes.gpkg
    └── <service>_analysis_report.txt
```

| Output File | Description |
|---|---|
| `*_accessibility.csv` | A district-level table containing the calculated accessibility indicators for all 22 districts. |
| `*_accessibility.gpkg` | The district boundary layer enriched with the calculated indicators, ready for visualization and further analysis in QGIS. |
| `*_shortest_routes.gpkg` | Spatial line geometries representing the calculated shortest road-network routes between district centroids and the nearest facilities, where a route is available. |
| `*_analysis_report.txt` | A summary of the execution, including the number of input features, buffer radius, network statistics, and processing information. |

## Validation and Reproducibility

The generated CSV and GeoPackage files can be opened in QGIS and compared with the corresponding outputs of the original QGIS workflow.

The following checks can be used to review the results:

- Each CSV file should contain 22 district records.
- Buffer coverage percentages should fall between 0 and 100.
- Facility counts, density, and population-based indicators can be checked against their corresponding calculations.
- Network distances should generally be greater than or equal to straight-line distances.
- Small differences in network distances may occur due to differences in how road connections and snapping operations are implemented.

## Limitations

The road network is modeled as an undirected graph. One-way restrictions, bridges, tunnels, and pedestrian access limitations are not explicitly considered. Network distances represent route lengths rather than travel times.

Distance calculations are based on district centroids rather than individual residential locations. If no connected road-network route is found, the network distance remains empty and is not replaced by the Euclidean distance.

These scripts are intended to provide a reproducible Python-based implementation of the project's QGIS accessibility analysis.
