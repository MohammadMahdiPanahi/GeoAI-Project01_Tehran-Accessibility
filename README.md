# GeoAI-Project01_Tehran-Accessibility

## Spatial Accessibility to Essential Urban Services in Tehran, Iran

A GIS-based project focused on evaluating the spatial distribution and accessibility of essential urban services across the 22 municipal districts of Tehran using spatial analysis, network analysis, and multi-criteria evaluation.

## Project Overview

This project investigates the spatial accessibility of eight essential urban service categories in Tehran, including:

- Hospitals
- Pharmacies
- Fire Stations
- Police Stations
- Schools
- Universities
- Metro Stations
- Parks and Green Spaces

The main objective is to identify spatial differences in service availability, distribution, and accessibility across Tehran's municipal districts.

## Data Sources

The analysis integrates three main spatial and statistical data sources:

- **OpenStreetMap (OSM):** Service locations and municipal district boundaries, extracted using the Overpass API.
- **Geofabrik:** Road network data for shortest-path analysis.
- **Statistical Center of Iran:** District-level population data (1399 / 2020–2021).

The final dataset includes **8,398 mapped service features** across the study area.

## Methodology & Workflow

The project follows an integrated GIS and Python-based workflow consisting of five main stages:

**1. Data Collection & Preparation**
- Extracting urban service locations and district boundaries from OSM.
- Cleaning spatial data, removing duplicates, and checking geometries.
- Preparing road network and population datasets.

**2. Spatial Distribution Analysis**
- Calculating the number of facilities in each district.
- Measuring facility density (facilities per km²).
- Calculating service availability per 10,000 residents.

**3. Buffer & Proximity Analysis**
- Applying service-specific buffer zones to measure geographic coverage.
- Calculating Euclidean distances to the nearest facilities.
- Comparing accessibility patterns across districts.

**4. Road Network Analysis**
- Preparing the road network for shortest-path calculations.
- Implementing Dijkstra's algorithm in Python.
- Calculating and comparing road-network distances with Euclidean distances.

**5. Composite Accessibility Assessment (UASI)**
- Generating distance-based raster layers in ArcGIS Pro.
- Reclassifying accessibility values.
- Applying weighted overlay to integrate service accessibility indicators.
- Producing a composite Urban Accessibility to Services Index (UASI) for Tehran.

## Tools & Technologies

- **QGIS:** Vector data preparation, spatial analysis, and validation.
- **ArcGIS Pro:** Raster-based distance analysis, reclassification, and weighted overlay.
- **Python:** Data processing, statistical analysis, Dijkstra's shortest-path algorithm, and QGIS–Python validation.
- **OpenStreetMap & Overpass API:** Spatial data acquisition.

## Key Findings

- A total of **8,398 mapped service features** were analyzed across 22 municipal districts.
- Significant spatial inequalities were observed in the distribution and accessibility of urban services.
- Road-network distances were consistently greater than Euclidean distances across all service categories.
- District-level UASI scores ranged from **7.60 in District 21 to 9.50 in District 7**.
- Lower composite accessibility scores were generally observed in peripheral western and southwestern districts.

## Repository Contents

This repository includes:

- Eight district-level CSV files containing calculated accessibility indicators.
- Spatial data and archived raw OSM extracts.
- Overpass API queries and a data dictionary.
- Python scripts for indicator calculation, Dijkstra routing, and QGIS–Python validation.
- QGIS and ArcGIS Pro processing parameters and analytical settings.

## Limitations

The results represent geographic accessibility rather than actual travel time, service capacity, or quality. The analysis is also subject to OSM data completeness, population-data limitations, road-network assumptions, and the selected weights and classification thresholds used in the composite index.

## Project Team Members

- Mohammad Mahdi Panahi
- Soheil Azimi
- Parsa Sepahvand
- Ehsan Mohammadi
- Ali Ghobakhloo
- Mohammad Reza Alizadegan
- Hossein Beiki
- Dorsa Behnam
- Mahan Mahjoob

---

**Project:** GeoAI-Project01_Tehran-Accessibility

**Focus Areas:** GeoAI | GIS | Urban Accessibility | Spatial Analysis | Network Analysis | Multi-Criteria Decision Analysis (MCDA)
