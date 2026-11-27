# The Geography of Emergency Access

**Working title:** *The Geography of Emergency Access: Measuring Unequal Reachability to Public Shelters in Orange County, Florida*

## Research question
How does modeled emergency-shelter driving accessibility across Orange County change under congestion and hypothetical flood-related network disruption, and how do outcomes compare across census tracts with different zero-vehicle household shares?

## Scope and status
This is a student research project/pipeline. The shelter roster supplied by the project author is stored in `data/shelters_verified.csv`; it has not been independently authenticated by this repository. The pipeline has **not** yet completed an end-to-end live-data run. Do not report model results, make claims about inequity, or submit the manuscript until the data pull, geocoding, routing, and output QA are complete.

## Four scenarios
1. **Baseline free-flow:** shortest modeled drive time to the nearest general-public-eligible shelter.
2. **Moderate congestion:** baseline time divided by 0.75 (uniform 25% speed reduction assumption).
3. **Severe congestion:** baseline time divided by 0.50 (uniform 50% speed reduction assumption).
4. **Flood-exposure stress test:** remove road edges intersecting FEMA mapped flood hazard polygons and rerun shortest paths. This is a hypothetical mapped-exposure test, not a prediction of event-specific flooding or road closures.

## Study area and inputs
- Orange County, Florida (county FIPS 12095).
- 2023 TIGER/Line tract geometry.
- 2023 ACS 5-year estimates for population and household vehicle availability (2019–2023 estimates).
- OpenStreetMap drivable road graph, retrieved at run time.
- FEMA National Flood Hazard Layer flood hazard zones, retrieved at run time.
- Shelter roster: 14 facilities supplied by the author; 11 marked general-public eligible and 3 PSN-only. Only the 11 public-eligible facilities are used for general-public routes. Coordinates are geocoded at run time and require manual match review.

## Method in brief
Census tract **geometric centroids** are snapped to nearest drivable network nodes; shelter street addresses are geocoded and snapped to the same network. Shortest travel times are calculated on a directed graph. The model does not add centroid-to-road or shelter-door access time, does not allocate residents to shelters by capacity, and does not model walking or transit. Zero-vehicle households are a tract-level descriptive measure; drive-time results are not direct measures of those households' personal mobility.

The tract geographic-zone categories (Urban Core, Suburban, Rural/Exurban) are operational definitions based on distance from downtown Orlando and population density. They should be presented as study-specific definitions, not universal urban/rural classifications.

## Automated source-data retrieval
A GitHub Actions workflow is included at `.github/workflows/download-source-data.yml`. To run it: open the repository's **Actions** tab → **Download source data (manual run)** → **Run workflow** → choose `main` → **Run workflow**. When it finishes, open the run and download the artifact named `orange-county-source-data`. The artifact contains TIGER/Line tract ZIP, ACS CSV, shelter geocoder CSV, and review CSV. The workflow is not automatically triggered and the artifact is temporary (30-day retention). Review the shelter matches manually.


## Requirements
Python 3.10 or 3.11 recommended. Use a fresh virtual environment.

## Reproduction (macOS/Linux)
From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The Census API requires a key for ACS requests. Request a free key from the Census Bureau and set it in your current terminal session:

```bash
export CENSUS_API_KEY="PASTE_YOUR_KEY_HERE"
python run_accessibility_model.py
```

The first run geocodes the shelter roster and stops for manual review. Inspect `data/processed/shelters_geocoded.csv` and verify all 14 facility matches. Correct any coordinates in that file if needed, then run the full analysis:

```bash
python run_accessibility_model.py --use-geocoded
```

Do not commit or paste a private key to GitHub. The pipeline does not write the key into result files.

### Windows (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:CENSUS_API_KEY="PASTE_YOUR_KEY_HERE"
python run_accessibility_model.py
```

After manually reviewing geocoded matches, run:

```powershell
python run_accessibility_model.py --use-geocoded
```

## Outputs expected after a successful run
- `data/processed/shelters_geocoded.csv` — coordinates and geocoder matches for all facilities.
- `data/processed/orange_county_acs_tracts.geojson` — tract geometry and selected ACS values.
- `data/processed/tract_accessibility_results.csv` — tract-level scenario travel times and grouping fields.
- `outputs/summary_tables.csv` — tables for geographic-zone, scenario-threshold, and zero-vehicle quartile summaries.
- `outputs/run_metadata.json` — timestamp and methodological/output metadata.
- `figures/fig1_baseline_accessibility.png`
- `figures/fig2_flood_disruption.png`
- `figures/fig3_zero_vehicle_comparison.png`

## Before interpreting or publishing results: QA checklist
- [ ] Confirm all shelter geocoder matches by verifying the correct facility on a map; document corrections.
- [ ] Confirm the 11 general-public sites meet the study eligibility definition. The CSV is an author-supplied roster, not proof of current activation or capacity.
- [ ] Check tract count and county population against a reputable Census summary for the same vintage.
- [ ] Check tract centroid and shelter snaps; inspect outliers.
- [ ] Check graph extent, nodes/edges, and OSM retrieval notes.
- [ ] Confirm FEMA coverage, flood-edge removal, and graph connectivity.
- [ ] Inspect all figures at full resolution.
- [ ] Verify scenario monotonicity (congestion cannot reduce times; edge removal cannot improve shortest paths).
- [ ] Verify table population sums, denominators, thresholds, and quartile labels against the tract-level CSV.
- [ ] Save source retrieval timestamps and versions.

## Limitations
- Geometric tract centroids are proxies for residents.
- Network snapping omits access distance.
- OSM coverage and estimated edge speeds affect travel times.
- ACS estimates include sampling error.
- FEMA mapped-zone intersections are not actual storm road closures.
- Shelter activation, capacity, eligibility, queues, transport modes, and resident choices are not modeled.
- Driving access is not walking access. Zero-vehicle tract shares only provide group context, not individual mobility.

## Data sources
- Census TIGER/Line 2023: https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2023.html
- Census ACS 2023 API: https://api.census.gov/data/2023/acs/acs5.html
- Census API key: https://api.census.gov/data/key_signup.html
- Census geocoder: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html
- OSM / OSMnx: https://osmnx.readthedocs.io/
- FEMA NFHL: https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer

## Citation and archiving
After the analysis and manuscript are complete, create a GitHub release and archive it with Zenodo to obtain a DOI. Update `CITATION.cff` and the manuscript with that DOI. OSF Preprints is a separate preprint submission step; submit only a finished paper with checked results and complete references. A DOI is not equivalent to journal publication or peer review.

## Current status
The code and input roster are uploaded as a research pipeline. The end-to-end live analysis has not been run, and results are not available yet.
