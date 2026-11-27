# Distance-based accessibility results and QA

## Scope
This analysis measures straight-line distance from 2023 census tract geometric centroids to the nearest of 11 project-supplied public-eligible shelter locations. It is a proximity measure, not driving time or road-route distance.

## Input QA
- Tracts joined to ACS: 267
- Population estimate summed across tracts: 1,440,471
- Households summed across tracts: 508,907
- Zero-vehicle households summed across tracts: 27,551
- Zero-vehicle share of summed households: 5.41%
- Public-eligible shelters used: 11
- OC-10 Lake Nona High uses a manually sourced point; pin review is still needed.
- Zero-vehicle-share analysis includes 265 tracts; 2 tracts with missing household denominator are excluded from quartile/correlation tests.
- Zero-vehicle-share analysis includes 265 tracts; 2 tracts with missing household denominator are excluded from quartile/correlation tests.

## Association
Spearman correlation between tract zero-vehicle-household share and centroid distance: rho=-0.1424, p=0.02042 (n=265). This is descriptive, tract-level correlation, not individual-level or causal evidence.
Quartile tests: Kruskal-Wallis H=7.2048, p=0.06565; Q4-vs-Q1 Mann-Whitney U=1800.0, p=0.0647.

## Distance-threshold coverage
|   distance_threshold_miles |   tracts_within |   tracts_total |   pct_tracts_within |   population_within |   population_total |   pct_population_within |   population_beyond |
|---------------------------:|----------------:|---------------:|--------------------:|--------------------:|-------------------:|------------------------:|--------------------:|
|                          3 |             127 |            267 |               47.57 |    653675           |        1.44047e+06 |                   45.38 |              786796 |
|                          5 |             215 |            267 |               80.52 |         1.11932e+06 |        1.44047e+06 |                   77.71 |              321149 |
|                         10 |             267 |            267 |              100    |         1.44047e+06 |        1.44047e+06 |                  100    |                   0 |
|                         15 |             267 |            267 |              100    |         1.44047e+06 |        1.44047e+06 |                  100    |                   0 |

## Boundary-distance sensitivity (tract boundary to shelter)
|   boundary_distance_threshold_miles |   tracts_within |   population_within |   population_total |   pct_population_within |
|------------------------------------:|----------------:|--------------------:|-------------------:|------------------------:|
|                                   3 |             187 |         1.01044e+06 |        1.44047e+06 |                   70.15 |
|                                   5 |             248 |         1.33177e+06 |        1.44047e+06 |                   92.45 |
|                                  10 |             267 |         1.44047e+06 |        1.44047e+06 |                  100    |

## Boundary-distance sensitivity (tract boundary to shelter)
|   boundary_distance_threshold_miles |   tracts_within |   population_within |   population_total |   pct_population_within |
|------------------------------------:|----------------:|--------------------:|-------------------:|------------------------:|
|                                   3 |             187 |         1.01044e+06 |        1.44047e+06 |                   70.15 |
|                                   5 |             248 |         1.33177e+06 |        1.44047e+06 |                   92.45 |
|                                  10 |             267 |         1.44047e+06 |        1.44047e+06 |                  100    |

## Zero-vehicle quartile comparison
| quartile   |   tract_count |   zero_vehicle_pct_min |   zero_vehicle_pct_max |   population |   mean_centroid_distance_miles |   median_centroid_distance_miles |   population_weighted_mean_distance_miles |   mean_boundary_distance_miles |
|:-----------|--------------:|-----------------------:|-----------------------:|-------------:|-------------------------------:|---------------------------------:|------------------------------------------:|-------------------------------:|
| Q1 Lowest  |            67 |                   0    |                   1.48 |       354344 |                          3.448 |                            3.239 |                                     3.582 |                          2.366 |
| Q2         |            66 |                   1.49 |                   3.79 |       352797 |                          3.609 |                            3.49  |                                     3.707 |                          2.675 |
| Q3         |            66 |                   3.79 |                   7.62 |       384217 |                          3.214 |                            2.992 |                                     3.462 |                          2.212 |
| Q4 Highest |            66 |                   7.67 |                  28.95 |       335979 |                          2.852 |                            2.666 |                                     2.878 |                          2.123 |

## Caveats
- Geometric centroids may not reflect where residents are concentrated within tracts.
- Straight-line distances are generally shorter than road-network distances; do not interpret as drive distances, travel times, or safe-access guarantees.
- The shelter list is project-supplied, based on cited past shelter sources, and is not a current activation/capacity list.
- Coordinate review is needed, especially the manual Lake Nona High point.
- ACS estimates are subject to sampling error; margins of error were not analyzed.
- The 3-, 5-, 10-, and 15-mile cutoffs are descriptive thresholds, not official standards.
- Results are ecological. Tract zero-vehicle rates do not identify individual households or their travel capability.
