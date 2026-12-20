# UASI Results

This directory contains two CSV files presenting the results of the **Urban Accessibility Suitability Index (UASI)** analysis. Together, they provide a citywide overview of accessibility conditions and a district-level statistical assessment for all 22 municipal districts of Tehran.

## CSV Files

### 1. `citywide_class_shares.csv`

This file presents the percentage of Tehran's total valid UASI raster area falling within each of the five accessibility classes.

It contains two columns:

- `class`: UASI classification category.
- `pct_area`: Percentage of the total valid raster area assigned to that category.

The reported citywide distribution is:

| UASI Class | Area (%) |
|---|---:|
| Very Poor | 3.3 |
| Poor | 11.1 |
| Moderate | 18.6 |
| Good | 29.5 |
| Very Good | 37.5 |

The percentages sum to 100% and provide a summary of the overall spatial distribution of UASI classes across Tehran.

### 2. `table7_district_uasi.csv`

This file provides district-level UASI statistics for all 22 municipal districts of Tehran. Each row represents one district and summarizes the distribution of UASI raster values within its boundaries.

The table contains the following groups of attributes:

- **District Identification:** `name:en` and `district_no`.
- **Raster Coverage:** `n_cells`, indicating the number of valid raster cells included in the district-level analysis.
- **Descriptive Statistics:** `mean`, `sd`, `median`, `min`, and `max`, describing the distribution of UASI values within each district.
- **Mean-Based Classification:** `class_of_mean`, identifying the UASI class assigned to the district based on its mean value.
- **Class Area Distribution:** `pct_very_poor`, `pct_poor`, `pct_moderate`, `pct_good`, and `pct_very_good`, showing the percentage of each district's valid raster area belonging to each UASI class.
- **Combined Lower-Class Share:** `pct_poor_plus_very_poor`, representing the combined percentage of the district classified as Poor or Very Poor.
- **District Ranking:** `rank`, indicating the district's position based on its mean UASI value, with rank 1 representing the highest mean value.

## Key Results

Based on the district-level table:

- District 7 has the highest mean UASI value (9.502), while District 21 has the lowest (7.597).
- Nine districts are classified as Very Good, eight as Good, four as Moderate, and one as Poor based on their mean UASI values.
- District 21 has the largest combined Poor and Very Poor area share (47.430%).

## Purpose

These two tables serve complementary purposes. `citywide_class_shares.csv` summarizes the overall distribution of accessibility classes across Tehran, while `table7_district_uasi.csv` enables detailed comparison of UASI values and class distributions among the 22 municipal districts.

Together, they provide the numerical basis for interpreting and comparing the final composite accessibility index at both citywide and district levels.
