# Orange County Shelter Accessibility: Straight-Line Distance Model

This project now uses a **straight-line geographic proximity analysis**. The earlier driving-network/FEMA scenario workflow was removed from the Actions menu because live routing and flood-data services repeatedly timed out. This model is deliberately narrower and reproducible.

## Research question
How does straight-line proximity from Orange County, Florida census tracts to public-eligible emergency shelter locations vary, and how is proximity associated with tract-level zero-vehicle-household share?

## Preliminary findings (2023 tract inputs)
- **267 census tracts**; population estimate summed across tracts: **1,440,471**.
- Mean tract-centroid distance to nearest public-eligible shelter: **3.29 miles**; median **3.06**; population-weighted mean **3.42**.
- **77.71%** of the estimated population is in tracts with centroids within **5 straight-line miles** of a listed public-eligible shelter.
- **45.38%** is in tracts with centroids within **3 miles**.
- Zero-vehicle household share and distance have a weak negative correlation (**Spearman rho = -0.142, p = .020; n = 265**).
- Quartile differences are not significant at the .05 level (**Kruskal-Wallis p = .066; Q4-vs-Q1 Mann-Whitney p = .065**).

These are proximity results, **not driving-access or emergency-access estimates**. Shelter status, capacity, and coordinates require further validation.

## Data and methods
- 2023 TIGER/Line tract boundaries, filtered to Orange County (FIPS 12095).
- 2023 ACS 5-year estimates: B01001_001E (population), B08201_001E (households), and B08201_002E (households with no vehicle available).
- Eleven author-supplied general-public-eligible shelter coordinates are used; three PSN-only sites are excluded.
- Tract geometric centroids are projected with shelter points to EPSG:2236. Straight-line distances are calculated in feet and converted to miles.
- Minimum tract-boundary distance is calculated as a sensitivity descriptor.
- Distance thresholds: 3, 5, 10, and 15 miles; zero-vehicle-household quartiles; Spearman, Kruskal-Wallis, and Mann-Whitney tests.

## Reproduction
A GitHub Actions workflow automatically downloads the Census sources, runs the model, commits generated CSV/GeoJSON/figures, and uploads a 30-day artifact.

Manual run: **Actions → Run distance-based shelter accessibility model → Run workflow**.

## Outputs
- `data/processed/tract_distance_access_results.csv` — tract-level results
- `data/processed/orange_county_tract_distance_access.geojson` — tract geometries and distance attributes
- `outputs/analysis_summary.json` — key results
- `outputs/threshold_access_summary.csv` — centroid-based population coverage thresholds
- `outputs/boundary_threshold_sensitivity.csv` — tract-boundary distance sensitivity
- `outputs/boundary_threshold_sensitivity.csv` — boundary-distance coverage sensitivity
- `outputs/zero_vehicle_quartile_summary.csv` — quartile statistics
- `outputs/distance_model_qa_report.md` — QA report
- `manuscript/distance_based_preprint_draft.md` — preprint manuscript draft
- `figures/` — map and statistical plots
- `manuscript/` — draft manuscript

## Limitations
Straight-line distance is generally shorter than road distance and does not model driving time, traffic, closures, barriers, transit, walking, evacuation behavior, shelter activation/capacity, or resident assignment. Centroids do not represent population-weighted residential locations. ACS estimates have sampling error, not modeled here. Shelter roster and coordinates are project-compiled; visual pin review remains outstanding, especially Lake Nona High's manually sourced point. Tract-level findings cannot be inferred for individual households.

## Sources
- Census TIGER/Line 2023 Florida tracts: https://www2.census.gov/geo/tiger/TIGER2023/TRACT/tl_2023_12_tract.zip
- ACS 2023 5-year API: https://api.census.gov/data/2023/acs/acs5
- Census Geocoder: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html
