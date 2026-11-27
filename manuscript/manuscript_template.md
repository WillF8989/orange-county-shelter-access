# The Geography of Emergency Access: Measuring Unequal Reachability to Public Shelters in Orange County, Florida

**Author:** Will Ford  
**Draft template. Results not yet generated.**

> Do not submit this template as a preprint. Replace prompts only after the analysis is complete and independently checked.

## Abstract
[Background/purpose.] [Methods: Orange County, Florida; 2023 TIGER/Line tract geography; 2023 ACS 5-year estimates; OSM drive network; 11 author-supplied public-eligible shelters; four scenarios.] [Results: report only verified output values.] [Conclusion: summarize only supported findings.]

**Keywords:** emergency shelter; accessibility; network analysis; shortest paths; census tracts; zero-vehicle households; flood exposure; Orange County Florida

## 1. Introduction
[Motivate emergency shelter access; define the research question. Avoid unsupported claims about capacity or individual mobility.]

## 2. Data
### 2.1 Study area and tract geography
Orange County, Florida (FIPS 12095); 2023 TIGER/Line tract geography and geometric centroids.

### 2.2 Population and vehicle availability
2023 ACS 5-year estimates (2019–2023); variables and uncertainty should be explained.

### 2.3 Shelter locations
Describe the author-provided 14-site roster: 11 public-eligible and 3 PSN-only. Explain geocoding and manual verification. Do not imply current activation or capacity.

### 2.4 Road network and flood hazards
Document OSM road graph and FEMA NFHL layer, retrieval dates, and processing.

## 3. Methods
### 3.1 Centroid and network snapping
Tract centroids snapped to nearest drivable network node; disclose omitted access distance.

### 3.2 Shortest-path accessibility
Directed graph shortest travel time to nearest public-eligible shelter; describe OSMnx speed estimates.

### 3.3 Scenarios
1. Baseline free-flow.
2. Moderate congestion: baseline divided by 0.75.
3. Severe congestion: baseline divided by 0.50.
4. Hypothetical flood exposure: remove edges intersecting mapped FEMA flood zones and reroute.

Clarify scenarios are uniform sensitivity assumptions, not calibrated forecasts.

### 3.4 Grouping
Urban Core definition: within 6.5 mi of downtown and density >=2,500 people/sq mi. Rural/Exurban: density <1,000 or distance >16 mi. Otherwise Suburban. Define quartiles of zero-vehicle household share.

### 3.5 Outcomes
Drive time to nearest public-eligible shelter; tracts/population beyond 15 and 20 minutes; flood-disconnected tracts/population; reroute penalty; group summaries.

## 4. Results
### 4.1 County-wide baseline
[Insert checked baseline median/mean and threshold measures.]

### 4.2 Zone comparisons
[Insert verified zone summary table; describe only observed patterns.]

### 4.3 Scenario thresholds
[Insert verified 15/20-minute threshold table and disconnected population.]

### 4.4 Zero-vehicle quartiles
[Insert verified baseline and flood-penalty comparisons.]

### 4.5 Figures
[Include figures 1–3 after visual QA with captions and alt text.]

## 5. Discussion
[Interpret only patterns supported by the outputs. Drive access is potential vehicle/shuttle reachability, not direct personal access for households without cars. FEMA intersection is not an actual road-closure prediction.]

## 6. Limitations
- Geometric centroids may not represent residential distribution.
- Nearest-node snapping omits access distance.
- OSM coverage and speed estimates affect modeled times.
- ACS data contain sampling uncertainty.
- FEMA-zone edge removal is a hypothetical stress test, not storm simulation.
- Shelter activation, capacity, eligibility, queues, transportation, and choice are not modeled.
- Zero-vehicle tract shares do not identify individuals; drive access is not pedestrian accessibility.

## 7. Conclusion
[Write a concise conclusion supported by checked results only.]

## Data and code availability
[Add repository link and Zenodo DOI after release; list source links and access dates.]

## References
[Add complete official Census, OSM/OSMnx, FEMA, and relevant emergency-access literature references.]
