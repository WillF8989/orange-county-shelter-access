"""Reproducible straight-line shelter-proximity model for Orange County, Florida.
No live road routing, Overpass, or FEMA requests are made.
Inputs: 2023 TIGER/Line tract geometry, 2023 ACS 5-year estimates,
and the project shelter-coordinate file.
"""
from pathlib import Path
import zipfile
import json
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from scipy.stats import spearmanr, mannwhitneyu, kruskal

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
FIGURES = ROOT / "figures"
for folder in (PROCESSED, OUTPUTS, FIGURES):
    folder.mkdir(parents=True, exist_ok=True)

ACS_PATH = RAW / "acs_2023_5yr_orange_county_tract.csv"
TIGER_ZIP = RAW / "tigerline_2023_tracts_fl.zip"
SHELTER_PATH = PROCESSED / "shelters_distance_model_input.csv"
CRS_DISTANCE = "EPSG:2236"  # Florida East, US survey feet

def main():
    acs = pd.read_csv(ACS_PATH, dtype=str)
    acs["GEOID"] = acs.state.str.zfill(2) + acs.county.str.zfill(3) + acs.tract.str.zfill(6)
    for col in ("B01001_001E", "B08201_001E", "B08201_002E"):
        acs[col] = pd.to_numeric(acs[col], errors="coerce")
    acs = acs.rename(columns={
        "NAME": "acs_tract_name",
        "B01001_001E": "population",
        "B08201_001E": "households",
        "B08201_002E": "zero_vehicle_households",
    })
    acs["zero_vehicle_pct"] = 100 * acs.zero_vehicle_households / acs.households.replace(0, np.nan)

    if not (RAW / "tigerline_tracts_fl").exists():
        (RAW / "tigerline_tracts_fl").mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(TIGER_ZIP) as z:
            z.extractall(RAW / "tigerline_tracts_fl")
    tract_shp = RAW / "tigerline_tracts_fl" / "tl_2023_12_tract.shp"
    tracts = gpd.read_file(tract_shp)
    tracts = tracts[(tracts.STATEFP == "12") & (tracts.COUNTYFP == "095")].copy()
    tracts["GEOID"] = tracts.STATEFP + tracts.COUNTYFP + tracts.TRACTCE
    tracts = tracts.merge(acs[["GEOID", "acs_tract_name", "population", "households",
                               "zero_vehicle_households", "zero_vehicle_pct"]], on="GEOID", how="inner")
    shelters = pd.read_csv(SHELTER_PATH)
    shelters["general_public_eligible"] = shelters.general_public_eligible.astype(bool)
    public = shelters[shelters.general_public_eligible].copy()
    if public[["lat", "lon"]].isna().any().any():
        raise ValueError("Missing public shelter coordinates; review before computing.")

    tracts = tracts.to_crs(CRS_DISTANCE)
    public_gdf = gpd.GeoDataFrame(public, geometry=gpd.points_from_xy(public.lon, public.lat), crs="EPSG:4326").to_crs(CRS_DISTANCE)
    centroids = tracts.geometry.centroid
    distances_ft = np.column_stack([centroids.distance(p) for p in public_gdf.geometry])
    nearest_idx = distances_ft.argmin(axis=1)
    tracts["centroid_nearest_shelter_miles"] = distances_ft.min(axis=1) / 5280
    tracts["nearest_public_shelter_id"] = public.iloc[nearest_idx].shelter_id.to_numpy()
    tracts["nearest_public_shelter_name"] = public.iloc[nearest_idx]["name"].to_numpy()
    boundary_ft = np.column_stack([tracts.geometry.distance(p) for p in public_gdf.geometry])
    tracts["boundary_nearest_shelter_miles"] = boundary_ft.min(axis=1) / 5280
    tracts["centroid_minus_boundary_miles"] = tracts.centroid_nearest_shelter_miles - tracts.boundary_nearest_shelter_miles
    tracts["zero_vehicle_quartile"] = pd.qcut(
        tracts.zero_vehicle_pct.rank(method="first"), 4,
        labels=["Q1 Lowest", "Q2", "Q3", "Q4 Highest"]
    )

    total_population = int(tracts.population.sum())
    threshold_rows = []
    for threshold in (3, 5, 10, 15):
        within = tracts.centroid_nearest_shelter_miles <= threshold
        pop_within = int(tracts.loc[within, "population"].sum())
        threshold_rows.append({
            "distance_threshold_miles": threshold,
            "tracts_within": int(within.sum()),
            "tracts_total": len(tracts),
            "pct_tracts_within": round(100 * within.mean(), 2),
            "population_within": pop_within,
            "population_total": total_population,
            "pct_population_within": round(100 * pop_within / total_population, 2),
            "population_beyond": total_population - pop_within,
        })
    thresholds = pd.DataFrame(threshold_rows)
    boundary_rows = []
    for threshold in (3, 5, 10):
        within = tracts.boundary_nearest_shelter_miles <= threshold
        population_within = int(tracts.loc[within, "population"].sum())
        boundary_rows.append({
            "boundary_distance_threshold_miles": threshold,
            "tracts_within": int(within.sum()),
            "population_within": population_within,
            "population_total": total_population,
            "pct_population_within": round(100 * population_within / total_population, 2),
        })
    boundary_thresholds = pd.DataFrame(boundary_rows)
    quartile_rows = []
    for quartile, group in tracts.groupby("zero_vehicle_quartile", observed=True):
        quartile_rows.append({
            "quartile": str(quartile),
            "tract_count": len(group),
            "zero_vehicle_pct_min": round(group.zero_vehicle_pct.min(), 2),
            "zero_vehicle_pct_max": round(group.zero_vehicle_pct.max(), 2),
            "population": int(group.population.sum()),
            "mean_centroid_distance_miles": round(group.centroid_nearest_shelter_miles.mean(), 3),
            "median_centroid_distance_miles": round(group.centroid_nearest_shelter_miles.median(), 3),
            "population_weighted_mean_distance_miles": round(np.average(group.centroid_nearest_shelter_miles, weights=group.population), 3),
            "mean_boundary_distance_miles": round(group.boundary_nearest_shelter_miles.mean(), 3),
        })
    quartiles = pd.DataFrame(quartile_rows)
    valid_vehicle = tracts.zero_vehicle_pct.notna()
    rho = spearmanr(tracts.loc[valid_vehicle, "zero_vehicle_pct"],
                   tracts.loc[valid_vehicle, "centroid_nearest_shelter_miles"])
    qgroups = [tracts.loc[valid_vehicle & (tracts.zero_vehicle_quartile == q),
                         "centroid_nearest_shelter_miles"]
               for q in ["Q1 Lowest", "Q2", "Q3", "Q4 Highest"]]
    q4_q1_mw = mannwhitneyu(qgroups[3], qgroups[0], alternative="two-sided")
    quartile_kw = kruskal(*qgroups)

    result_cols = ["GEOID", "NAME", "acs_tract_name", "population", "households",
                   "zero_vehicle_households", "zero_vehicle_pct", "zero_vehicle_quartile",
                   "centroid_nearest_shelter_miles", "boundary_nearest_shelter_miles",
                   "centroid_minus_boundary_miles", "nearest_public_shelter_id",
                   "nearest_public_shelter_name"]
    tracts[result_cols].to_csv(PROCESSED / "tract_distance_access_results.csv", index=False)
    tracts.to_crs("EPSG:4326")[result_cols + ["geometry"]].to_file(
        PROCESSED / "orange_county_tract_distance_access.geojson", driver="GeoJSON")
    thresholds.to_csv(OUTPUTS / "threshold_access_summary.csv", index=False)
    quartiles.to_csv(OUTPUTS / "zero_vehicle_quartile_summary.csv", index=False)
    boundary_thresholds.to_csv(OUTPUTS / "boundary_threshold_sensitivity.csv", index=False)

    summary = {
        "tract_count": int(len(tracts)),
        "population_sum": total_population,
        "mean_centroid_distance_miles": float(tracts.centroid_nearest_shelter_miles.mean()),
        "median_centroid_distance_miles": float(tracts.centroid_nearest_shelter_miles.median()),
        "population_weighted_mean_centroid_distance_miles": float(np.average(tracts.centroid_nearest_shelter_miles, weights=tracts.population)),
        "mean_boundary_distance_miles": float(tracts.boundary_nearest_shelter_miles.mean()),
        "mean_centroid_minus_boundary_distance_miles": float(tracts.centroid_minus_boundary_miles.mean()),
        "tracts_in_zero_vehicle_analysis": int(tracts.zero_vehicle_pct.notna().sum()),
        "zero_vehicle_missing_tracts": tracts.loc[tracts.zero_vehicle_pct.isna(), "GEOID"].tolist(),
        "households_sum": int(tracts.households.sum()),
        "zero_vehicle_households_sum": int(tracts.zero_vehicle_households.sum()),
        "zero_vehicle_share_percent": round(100 * tracts.zero_vehicle_households.sum() / tracts.households.sum(), 4),
        "spearman_zero_vehicle_pct_vs_centroid_distance": {"rho": float(rho.statistic), "p_value": float(rho.pvalue)},
        "quartile_tests": {
            "kruskal_H": float(quartile_kw.statistic), "kruskal_p": float(quartile_kw.pvalue),
            "Q4_vs_Q1_mann_whitney_U": float(q4_q1_mw.statistic),
            "Q4_vs_Q1_mann_whitney_p": float(q4_q1_mw.pvalue),
        },
        "analysis_type": "Straight-line geographic proximity; not driving time or route distance",
        "public_eligible_shelters_used": int(len(public)),
        "manual_coordinate_site": "OC-10 Lake Nona High School; pin confirmation pending",
        "thresholds": threshold_rows,
        "boundary_threshold_sensitivity": boundary_rows,
        "quartiles": quartile_rows,
    }
    (OUTPUTS / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Map of centroid-distance values by tract.
    fig, ax = plt.subplots(figsize=(10, 8), dpi=300)
    tracts.to_crs("EPSG:4326").plot(column="centroid_nearest_shelter_miles", cmap="OrRd",
        legend=True, legend_kwds={"label": "Straight-line miles to nearest public shelter", "shrink": .75},
        edgecolor="white", linewidth=.18, ax=ax)
    ax.scatter(public.lon, public.lat, marker="^", s=30, c="navy", edgecolors="white", linewidths=.4,
              label=f"Public-eligible shelters (n={len(public)})", zorder=4)
    ax.set_title("Orange County Tract Centroids: Distance to Nearest Public-Eligible Shelter")
    ax.axis("off"); ax.legend(loc="lower left"); plt.tight_layout()
    fig.savefig(FIGURES / "fig1_straight_line_shelter_distance.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5), dpi=300)
    quartile_plot = tracts.groupby("zero_vehicle_quartile", observed=True).centroid_nearest_shelter_miles.mean()
    quartile_plot.plot(kind="bar", ax=ax)
    ax.set_ylabel("Mean straight-line distance (miles)")
    ax.set_xlabel("Tract quartile by zero-vehicle household share")
    ax.set_title("Mean Shelter Distance Across Zero-Vehicle Household Quartiles")
    plt.xticks(rotation=0); plt.tight_layout()
    fig.savefig(FIGURES / "fig2_zero_vehicle_quartiles_distance.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5), dpi=300)
    tracts.centroid_nearest_shelter_miles.hist(bins=25, ax=ax)
    ax.set_xlabel("Straight-line miles to nearest public shelter"); ax.set_ylabel("Census tracts")
    ax.set_title("Distribution of Tract-Centroid Shelter Distances")
    plt.tight_layout(); fig.savefig(FIGURES / "fig3_distance_distribution.png", dpi=300); plt.close(fig)

    report = f"""# Distance-based accessibility results and QA

## Scope
This analysis measures straight-line distance from 2023 census tract geometric centroids to the nearest of 11 project-supplied public-eligible shelter locations. It is a proximity measure, not driving time or road-route distance.

## Input QA
- Tracts joined to ACS: {len(tracts)}
- Population estimate summed across tracts: {total_population:,}
- Households summed across tracts: {int(tracts.households.sum()):,}
- Zero-vehicle households summed across tracts: {int(tracts.zero_vehicle_households.sum()):,}
- Zero-vehicle share of summed households: {summary['zero_vehicle_share_percent']:.2f}%
- Public-eligible shelters used: {len(public)}
- OC-10 Lake Nona High uses a manually sourced point; pin review is still needed.
- Zero-vehicle-share analysis includes {int(valid_vehicle.sum())} tracts; {len(tracts) - int(valid_vehicle.sum())} tracts with missing household denominator are excluded from quartile/correlation tests.

## Association
Spearman correlation between tract zero-vehicle-household share and centroid distance: rho={rho.statistic:.4f}, p={rho.pvalue:.4g} (n={int(valid_vehicle.sum())}). This is descriptive, tract-level correlation, not individual-level or causal evidence.
Quartile tests: Kruskal-Wallis H={quartile_kw.statistic:.4f}, p={quartile_kw.pvalue:.4g}; Q4-vs-Q1 Mann-Whitney U={q4_q1_mw.statistic:.1f}, p={q4_q1_mw.pvalue:.4g}.

## Distance-threshold coverage
{thresholds.to_markdown(index=False)}

## Boundary-distance sensitivity (tract boundary to shelter)
{boundary_thresholds.to_markdown(index=False)}

## Zero-vehicle quartile comparison
{quartiles.to_markdown(index=False)}

## Caveats
- Geometric centroids may not reflect where residents are concentrated within tracts.
- Straight-line distances are generally shorter than road-network distances; do not interpret as drive distances, travel times, or safe-access guarantees.
- The shelter list is project-supplied, based on cited past shelter sources, and is not a current activation/capacity list.
- Coordinate review is needed, especially the manual Lake Nona High point.
- ACS estimates are subject to sampling error; margins of error were not analyzed.
- The 3-, 5-, 10-, and 15-mile cutoffs are descriptive thresholds, not official standards.
- Results are ecological. Tract zero-vehicle rates do not identify individual households or their travel capability.
"""
    (OUTPUTS / "distance_model_qa_report.md").write_text(report, encoding="utf-8")
    print("Distance model completed.")
    print(f"Tracts: {len(tracts)}; population: {total_population:,}")
    print(f"Spearman rho={rho.statistic:.4f}; p={rho.pvalue:.4g}")
    print(thresholds.to_string(index=False))
    print(quartiles.to_string(index=False))

if __name__ == "__main__":
    main()
