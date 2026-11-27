# Straight-Line Proximity to Public-Eligible Emergency Shelters in Orange County, Florida: A Tract-Level Descriptive Analysis

**Preprint manuscript draft — November 27, 2026.** Preliminary; shelter pin verification and interpretation review remain outstanding.

## Abstract
This study describes straight-line proximity between Orange County, Florida census tracts and project-listed public-eligible emergency shelter sites, and tests whether tract-level distance is associated with zero-vehicle-household share. Using 2023 TIGER/Line tract geometries, 2023 ACS five-year estimates, and 11 public-eligible shelter points, tract geometric centroids are compared with the nearest listed shelter. Across 267 tracts, the mean distance is 3.29 miles (median 3.06; population-weighted mean 3.42). An estimated 77.71% of residents live in tracts whose centroids fall within five straight-line miles of a public-eligible shelter; 45.38% fall within three miles. Across 265 tracts with nonmissing zero-vehicle share, Spearman correlation is weakly negative (rho = -0.142, p = .020). Quartile-level differences are not significant at the .05 level (Kruskal-Wallis p = .066; Q4-vs-Q1 Mann-Whitney p = .065). This is a geographic proximity baseline, not a driving-access model: routes, travel time, traffic, barriers, transport modes, shelter capacity, and activation are not modeled.

## 1. Introduction
Shelters can be useful only if residents can reach an available facility. Shelter locations and neighborhood geography therefore form an important part of emergency planning. Straight-line proximity is a simple spatial indicator that can reveal patterns when detailed road-network modeling is unavailable, but it does not represent actual travel paths or mobility conditions.

Household vehicle availability is an important context for emergency mobility. This analysis asks whether census tracts with higher zero-vehicle-household shares are geographically farther from project-listed public-eligible shelters. The relationship could be negative rather than positive if no-vehicle households are more concentrated in urban areas with closer facilities. The goal is descriptive pattern detection and a reproducible baseline, not causal inference.

## 2. Data
**Census geography and population.** 2023 TIGER/Line census tracts for Florida were filtered to Orange County (FIPS 12095). Population is from ACS 2023 five-year table B01001, variable B01001_001E. Total households and households with no vehicle are from ACS table B08201, variables B08201_001E and B08201_002E. Zero-vehicle share is zero-vehicle households divided by total households times 100. The tract-summed population is 1,440,471; households total 508,907; zero-vehicle households total 27,551 (5.41%). These are sums of tract estimates, not an independently retrieved county-level total. ACS sampling margins of error are not incorporated.

**Shelter locations.** The project roster contains 14 facilities: 11 marked general-public-eligible and 3 PSN-only. The 11 public-eligible sites are used; PSN-only sites are excluded. Roster and eligibility labels were compiled from historical Orange County shelter references by the project author and do not verify current activation, capacity, or availability. Ten public-eligible coordinates are Census geocoder address matches. Lake Nona High (OC-10) is a manually sourced campus coordinate because the Census geocoder returned no match; its pin requires confirmation. All shelter pins should be visually reviewed.

## 3. Methods
Tract polygons and shelter points were projected to EPSG:2236 (Florida East, US survey feet). For each tract, a geometric centroid was calculated and its Euclidean distance to all 11 public-eligible shelter points was computed; the minimum was retained and converted from feet to miles (5,280 feet per mile). The nearest shelter identifier and name are recorded. A second measure, the minimum distance from the tract polygon boundary to a shelter, was computed as a sensitivity descriptor; it reflects the closest tract boundary point and not residents' locations.

Population and tract coverage are summarized at 3-, 5-, 10-, and 15-mile centroid thresholds. Tracts with a nonmissing zero-vehicle-household percentage are ranked and divided into four quartiles. Spearman correlation is calculated using the continuous percentage. Kruskal-Wallis compares quartile distance distributions; two-sided Mann-Whitney compares Q4 and Q1. Two tracts have missing zero-vehicle percentages: tract 165.15 has a population estimate of 13,134 but zero reported household denominator in the downloaded extract, and tract 9900 has zero population and zero households. They are excluded from the quartile and correlation analysis, leaving 265 tracts; they remain in population-distance thresholds.

## 4. Results

### Countywide proximity
Across 267 tracts, centroid distance averages 3.29 miles and has a median of 3.06 miles. Population-weighted mean is 3.42 miles; the maximum centroid distance is 9.39 miles. Mean tract-boundary distance is 2.34 miles, approximately 0.94 miles below centroid distance.

### Centroid threshold coverage

| Threshold | Tracts within | Population within | Population share | Population beyond |
|---|---:|---:|---:|---:|
| 3 miles | 127/267 (47.57%) | 653,675 | 45.38% | 786,796 |
| 5 miles | 215/267 (80.52%) | 1,119,322 | 77.71% | 321,149 |
| 10 miles | 267/267 | 1,440,471 | 100.00% | 0 |
| 15 miles | 267/267 | 1,440,471 | 100.00% | 0 |

At the five-mile centroid cutoff, 321,149 residents (22.29% of the estimated population) live in tracts whose centroids are farther than five miles from the nearest listed shelter. All tract centroids are within ten miles.

### Boundary-distance sensitivity

| Boundary threshold | Tracts within | Population within | Population share |
|---|---:|---:|---:|
| 3 miles | 187/267 | 1,010,443 | 70.15% |
| 5 miles | 248/267 | 1,331,773 | 92.45% |
| 10 miles | 267/267 | 1,440,471 | 100.00% |

Boundary distance increases apparent five-mile coverage from 77.71% to 92.45% because it measures the nearest point on a tract polygon rather than a centroid or a residential location.

### Zero-vehicle quartiles

| Quartile | Zero-vehicle-share range | Tracts | Population | Mean distance | Median | Population-weighted mean |
|---|---:|---:|---:|---:|---:|
| Q1 lowest | 0.00–1.48% | 67 | 354,344 | 3.448 | 3.239 | 3.582 |
| Q2 | 1.49–3.79% | 66 | 352,797 | 3.609 | 3.490 | 3.707 |
| Q3 | 3.79–7.62% | 66 | 384,217 | 3.214 | 2.992 | 3.462 |
| Q4 highest | 7.67–28.95% | 66 | 335,979 | 2.852 | 2.666 | 2.878 |

The quartile pattern is not monotonic. Q4 mean distance is about 0.60 miles lower than Q1, contrary to a simple expectation that areas with higher zero-vehicle shares are farther from shelters.

### Statistical results
Spearman correlation is weakly negative (rho = -0.142, p = .020; n = 265). The Kruskal-Wallis test does not reach the .05 significance threshold (H = 7.205, p = .066). The Q4-versus-Q1 Mann-Whitney test also does not reach .05 (U = 1,800, p = .065). These are descriptive tract-level results and do not establish a household-level relationship or causal effect.

## 5. Discussion
Higher zero-vehicle-household shares do not correspond to longer straight-line shelter distances in this county dataset. The weak negative association and shorter Q4 average could reflect concentration of zero-vehicle households in urban areas with closer public facilities. This explanation remains a hypothesis: the analysis does not control for population density, income, age, disability, facility size, or neighborhood structure.

The threshold findings provide a geographic baseline, but straight-line distances are shorter than actual road routes and cannot indicate time-to-reach or safe access. The substantial difference between centroid- and boundary-based coverage shows how sensitive threshold estimates are to the origin point. Neither measure accounts for within-tract population distribution.

## 6. Limitations
Straight-line distances do not model road routes, travel time, traffic, road closures, barriers, bridges, flood conditions, walking, transit, evacuation behavior, or household vehicle availability. Shelters are treated as equally available points; capacity, registration, queues, activation, and assignment are not modeled. Shelter roster and coordinate validation remain incomplete, particularly the manual Lake Nona High point. ACS estimates have sampling error, and margins of error are not included. Quartile and correlation results are ecological and cannot be applied to individuals. The distance thresholds are analytic cutoffs, not official standards.

## 7. Conclusion
This study produces a reproducible baseline of straight-line shelter proximity across Orange County tracts. Mean centroid distance is 3.29 miles; 77.71% of the estimated population is in tracts within five miles. The highest zero-vehicle-share quartile is closer to listed shelters on average than the lowest quartile, but quartile tests are not statistically significant at .05 and the continuous association is weak. The findings challenge a simple spatial assumption while underscoring the limits of proximity metrics. Future work should validate shelter locations and operational status, then incorporate road-network travel, population-weighted residential origins, capacity, disruption, and non-driving modes.

## References and data
- U.S. Census Bureau. 2023 TIGER/Line Census Tracts, Florida: https://www2.census.gov/geo/tiger/TIGER2023/TRACT/tl_2023_12_tract.zip
- U.S. Census Bureau. 2023 ACS 5-year estimates, tables B01001 and B08201: https://api.census.gov/data/2023/acs/acs5
- U.S. Census Bureau. Census Geocoder documentation: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html
- Orange County Newsroom. Milton Updates (October 2024), historical shelter roster: https://newsroom.ocfl.net/media-advisories/press-releases/2024/10/milton-updates/\n- Shelter roster: project-compiled historical source references; not an independently verified current activation list.
