# Project Charter & Methodology | GeoAI Step 01
**Project Title:** Spatial Accessibility to Urban Services in Tehran Using Vector GIS  
 
## 1. Project Scope & Objectives
The primary objective of this project is to evaluate spatial accessibility to essential urban services (metro stations, hospitals, green spaces, schools, pharmacies, and fire stations) across Tehran's districts and neighborhoods. The project aims to identify spatial inequalities and construct a comprehensive **Urban Service Accessibility Index (USAI)** using Vector GIS tools and a fully reproducible Python workflow.

## 2. Study Area
* **Location:** Tehran, Iran
* **Spatial Unit:** Districts (22 zones) and Neighborhoods (Mahallat)

## 3. Key Research Questions
1. Which districts/neighborhoods have optimal access to metro stations and health services?
2. How balanced is the spatial distribution of green spaces, schools, and essential facilities?
3. Which areas suffer from multi-service accessibility deficits?
4. How can a composite spatial accessibility index (USAI) be constructed and validated?

## 4. File Naming Conventions & Standards
To ensure reproducibility and clean organization across QGIS and Python workflows:
* **File & Layer Names:** Strict lower_case_with_underscores (e.g., `tehran_boundary.geojson`, `hospitals_buffer_500m.gpkg`). No spaces or non-English characters.
* **Projections & CRS:** Metric CRS  for distance and buffer analysis.
* **Code Structure:** Python code must be modular, using relative paths within `src/` and `notebooks/`.

## 5. Reporting & Team Collaboration Workflow
* Tasks are tracked via the GitHub Project Board.
* Weekly progress updates will be submitted by team leads.
* Raw data is preserved in `data/raw/` and excluded from git tracking via `.gitignore`.
