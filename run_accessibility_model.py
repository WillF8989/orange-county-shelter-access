"""Orange County, FL emergency shelter drive-time accessibility model.
Runs four scenarios: baseline, moderate/severe congestion, and FEMA flood-exposure disruption.
See README for assumptions, limitations, and reproducibility notes.
"""
from pathlib import Path
import time
import os
import json
import sys
import argparse
from datetime import datetime, timezone
import requests
import numpy as np
import pandas as pd
import geopandas as gpd
import networkx as nx
import osmnx as ox
import matplotlib.pyplot as plt
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parent
for folder in ["data/processed", "figures", "outputs", "manuscript"]:
    (ROOT / folder).mkdir(parents=True, exist_ok=True)
ox.settings.use_cache = True
ox.settings.log_console = False
# Give Overpass longer to respond and retry transient capacity errors.
ox.settings.timeout = 180
ox.settings.overpass_rate_limit = True
WGS84 = "EPSG:4326"
FL_EAST = "EPSG:2236"
TIGER_URL = "https://www2.census.gov/geo/tiger/TIGER2023/TRACT/tl_2023_12_tract.zip"
ACS_URL = "https://api.census.gov/data/2023/acs/acs5"
FEMA_LAYER_URL = "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28/query"
SOURCE_ACCESS_TIMES = {}


def geocode_shelters(csv_path="data/shelters_verified.csv"):
    """Geocode shelter addresses using Census geocoder and save match metadata."""
    print("[1/6] Geocoding shelter addresses with the U.S. Census geocoder...")
    SOURCE_ACCESS_TIMES["census_geocoder_started_utc"] = datetime.now(timezone.utc).isoformat()
    df = pd.read_csv(ROOT / csv_path)
    required = {"shelter_id", "name", "address", "city", "state", "zip", "general_public_eligible"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Shelter CSV is missing required columns: {sorted(missing)}")
    lats, lons, matched_addresses, match_types = [], [], [], []
    for _, row in df.iterrows():
        full_addr = f"{row['address']}, {row['city']}, {row['state']} {row['zip']}"
        params = {"address": full_addr, "benchmark": "Public_AR_Current", "format": "json"}
        response = requests.get("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress", params=params, timeout=45)
        response.raise_for_status()
        payload = response.json()
        matches = payload.get("result", {}).get("addressMatches", [])
        if not matches:
            raise RuntimeError(f"Census geocoder returned no match for {row['shelter_id']}: {full_addr}. Manually check address.")
        match = matches[0]
        lon, lat = match["coordinates"]["x"], match["coordinates"]["y"]
        lats.append(lat)
        lons.append(lon)
        matched_addresses.append(match.get("matchedAddress", ""))
        match_types.append(match.get("matchType", ""))
        time.sleep(0.2)
    df["geocoded_lat"] = lats
    df["geocoded_lon"] = lons
    df["geocoder_matched_address"] = matched_addresses
    df["geocoder_match_type"] = match_types
    df.to_csv(ROOT / "data/processed/shelters_geocoded.csv", index=False)
    print(f"  Geocoded {len(df)} shelters. Manually verify each match before publishing.")
    return df


def fetch_tracts_and_acs():
    print("[2/6] Downloading 2023 TIGER/Line tracts and ACS 5-year data...")
    tracts = gpd.read_file(TIGER_URL)
    SOURCE_ACCESS_TIMES["tigerline_retrieved_utc"] = datetime.now(timezone.utc).isoformat()
    tracts = tracts[(tracts.STATEFP == "12") & (tracts.COUNTYFP == "095")].copy()
    tracts["GEOID"] = tracts.STATEFP + tracts.COUNTYFP + tracts.TRACTCE
    tracts = tracts.to_crs(WGS84)
    census_key = os.environ.get("CENSUS_API_KEY", "").strip()
    params = {"get": "NAME,B01001_001E,B08201_001E,B08201_002E", "for": "tract:*", "in": "state:12 county:095"}
    if census_key:
        params["key"] = census_key
    r = requests.get(ACS_URL, params=params, timeout=90)
    r.raise_for_status()
    rows = r.json()
    SOURCE_ACCESS_TIMES["acs_api_retrieved_utc"] = datetime.now(timezone.utc).isoformat()
    acs = pd.DataFrame(rows[1:], columns=rows[0])
    acs["GEOID"] = acs.state + acs.county + acs.tract
    for col in ["B01001_001E", "B08201_001E", "B08201_002E"]:
        acs[col] = pd.to_numeric(acs[col], errors="coerce")
    acs = acs.rename(columns={"B01001_001E": "population", "B08201_001E": "total_households", "B08201_002E": "zero_vehicle_households"})
    acs["zero_vehicle_pct"] = np.where(acs.total_households > 0, 100 * acs.zero_vehicle_households / acs.total_households, np.nan)
    gdf = tracts.merge(acs[["GEOID", "population", "total_households", "zero_vehicle_households", "zero_vehicle_pct"]], on="GEOID", how="inner")
    projected = gdf.to_crs(FL_EAST)
    downtown = gpd.GeoSeries([Point(-81.3792, 28.5383)], crs=WGS84).to_crs(FL_EAST).iloc[0]
    distance_mi = projected.geometry.centroid.distance(downtown) / 5280
    land_sqmi = pd.to_numeric(gdf["ALAND"], errors="coerce") / 2_589_988.11
    density = np.where(land_sqmi > 0, gdf.population / land_sqmi, np.nan)
    urban_core = (distance_mi <= 6.5) & (density >= 2500)
    rural_exurban = (density < 1000) | (distance_mi > 16.0)
    gdf["zone"] = np.select([urban_core, rural_exurban], ["Urban Core", "Rural / Exurban"], default="Suburban")
    gdf.to_file(ROOT / "data/processed/orange_county_acs_tracts.geojson", driver="GeoJSON")
    print(f"  Tracts: {len(gdf)}; population sum: {int(gdf.population.sum()):,}")
    return gdf


def build_road_graph():
    print("[3/6] Building OSM drivable road network...")
    SOURCE_ACCESS_TIMES["osm_network_started_utc"] = datetime.now(timezone.utc).isoformat()
    place = "Orange County, Florida, USA"
    graph = None
    last_error = None
    # The public Overpass service can temporarily return 502 when its queue is full.
    # Retry with exponential backoff instead of failing on the first transient response.
    for attempt in range(1, 7):
        try:
            print(f"  Overpass download attempt {attempt}/6...")
            graph = ox.graph_from_place(place, network_type="drive", simplify=True)
            break
        except Exception as exc:
            last_error = exc
            if attempt == 6:
                raise RuntimeError(
                    "OSM road-network download failed after six attempts. "
                    "This may be a temporary Overpass capacity issue; rerun the workflow later."
            ) from exc
            wait_seconds = min(30 * (2 ** (attempt - 1)), 300)
            print(f"  Overpass request failed: {exc}")
            print(f"  Waiting {wait_seconds}s before retry...")
            time.sleep(wait_seconds)
    if graph is None:
        raise RuntimeError(f"OSMnx returned no graph: {last_error}")
    graph = ox.add_edge_speeds(graph)
    graph = ox.add_edge_travel_times(graph)
    for _, _, _, d in graph.edges(keys=True, data=True):
        d["travel_min"] = float(d["travel_time"]) / 60
    SOURCE_ACCESS_TIMES["osm_network_retrieved_utc"] = datetime.now(timezone.utc).isoformat()
    print(f"  Graph: {graph.number_of_nodes():,} nodes, {graph.number_of_edges():,} edges")
    return graph


def query_fema_flood_zones(bbox, tile_size=0.15):
    """Fetch mapped FEMA flood zones by bounded tiled REST requests, paging results."""
    minx, miny, maxx, maxy = bbox
    features = []
    x = minx
    tile_total = max(1, int((maxx-minx)/tile_size)+1) * max(1, int((maxy-miny)/tile_size)+1)
    tile_count = 0
    while x < maxx:
        y = miny
        while y < maxy:
            tile_count += 1
            print(f"  FEMA tile {tile_count}/{tile_total}...", flush=True)
            tile = box(x, y, min(x + tile_size, maxx), min(y + tile_size, maxy))
            params = {
                "where": "FLD_ZONE IN ('A','AE','AH','AO','AR','A99','V','VE')",
                "geometry": f"{tile.bounds[0]},{tile.bounds[1]},{tile.bounds[2]},{tile.bounds[3]}",
                "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                "spatialRel": "esriSpatialRelIntersects", "outFields": "FLD_ZONE,SFHA_TF",
                "returnGeometry": "true", "outSR": 4326, "f": "geojson", "resultRecordCount": 1000,
            }
            offset = 0
            while True:
                params["resultOffset"] = offset
                response = None
                last_error = None
                # FEMA's ArcGIS endpoint can reset connections during large spatial queries.
                # Retry transient transport failures and 5xx/429 responses with backoff.
                for retry in range(1, 6):
                    try:
                        response = requests.get(FEMA_LAYER_URL, params=params, timeout=(30, 180))
                        if response.status_code == 429 or response.status_code >= 500:
                            raise requests.HTTPError(f"Transient FEMA HTTP {response.status_code}", response=response)
                        response.raise_for_status()
                        break
                    except (requests.RequestException, requests.Timeout) as exc:
                        last_error = exc
                        if retry == 5:
                            raise RuntimeError(
                                f"FEMA query failed after 5 attempts for tile {tile.bounds} "
                                f"offset {offset}: {last_error}"
                            ) from exc
                        wait = min(15 * (2 ** (retry - 1)), 120)
                        print(f"  FEMA tile request failed ({exc}); retry {retry}/5 after {wait}s", flush=True)
                        time.sleep(wait)
                payload = response.json()
                if "error" in payload:
                    raise RuntimeError(f"FEMA ArcGIS error: {payload['error']}")
                feats = payload.get("features", [])
                features.extend(feats)
                if len(feats) < 1000 or not payload.get("exceededTransferLimit", False):
                    break
                offset += len(feats)
            y += tile_size
        x += tile_size
    if not features:
        raise RuntimeError("FEMA query returned no polygons; check NFHL service availability/coverage.")
    flood = gpd.GeoDataFrame.from_features(features, crs=WGS84)
    flood = flood[flood.geometry.notna()].drop_duplicates(subset=["geometry"])
    return flood


def identify_flood_exposed_edges(graph):
    print("[4/6] Identifying roadway edges intersecting mapped FEMA flood zones...")
    SOURCE_ACCESS_TIMES["fema_nfhl_query_started_utc"] = datetime.now(timezone.utc).isoformat()
    nodes, edges = ox.graph_to_gdfs(graph)
    county_poly = nodes.to_crs(WGS84).unary_union.convex_hull
    try:
        floods = query_fema_flood_zones(county_poly.bounds)
        edges_proj = edges.reset_index().to_crs(FL_EAST)
        floods_proj = floods.to_crs(FL_EAST)
        joined = gpd.sjoin(edges_proj[["u", "v", "key", "geometry"]], floods_proj[["FLD_ZONE", "geometry"]], predicate="intersects", how="inner")
        keys = set(zip(joined.u, joined.v, joined.key))
        SOURCE_ACCESS_TIMES["fema_nfhl_retrieved_utc"] = datetime.now(timezone.utc).isoformat()
        print(f"  Flood-zone-intersecting edges: {len(keys):,}")
        return keys
    except Exception as exc:
        SOURCE_ACCESS_TIMES["fema_nfhl_status"] = "unavailable"
        SOURCE_ACCESS_TIMES["fema_nfhl_error"] = str(exc)
        print(f"  WARNING: FEMA flood data unavailable: {exc}")
        print("  Continuing with baseline and congestion scenarios. Flood scenario will be omitted.")
        return None


def route_scenarios(graph, tracts, shelters, flood_keys):
    print("[5/6] Running shortest-path travel-time scenarios...")
    public = shelters[shelters.general_public_eligible.astype(bool)].copy()
    graph_proj = ox.project_graph(graph, to_crs=FL_EAST)
    tract_centers = tracts.to_crs(FL_EAST).geometry.centroid
    tract_nodes = ox.nearest_nodes(graph_proj, X=tract_centers.x, Y=tract_centers.y)
    shelter_points = gpd.GeoDataFrame(public, geometry=gpd.points_from_xy(public.geocoded_lon, public.geocoded_lat), crs=WGS84).to_crs(graph_proj.graph["crs"])
    shelter_nodes = list(set(ox.nearest_nodes(graph_proj, X=shelter_points.geometry.x, Y=shelter_points.geometry.y)))
    graph_rev = graph_proj.reverse(copy=True)
    baseline = nx.multi_source_dijkstra_path_length(graph_rev, shelter_nodes, weight="travel_min")
    tracts["baseline_min"] = pd.Series(tract_nodes, index=tracts.index).map(baseline)
    tracts["mod_congestion_min"] = tracts.baseline_min / 0.75
    tracts["sev_congestion_min"] = tracts.baseline_min / 0.50
    if flood_keys is not None:
        flood_rev = graph_rev.copy()
        reverse_keys = [(v, u, k) for (u, v, k) in flood_keys if flood_rev.has_edge(v, u, k)]
        flood_rev.remove_edges_from(reverse_keys)
        disrupted = nx.multi_source_dijkstra_path_length(flood_rev, shelter_nodes, weight="travel_min")
        tracts["flood_disrupted_min"] = pd.Series(tract_nodes, index=tracts.index).map(disrupted)
        tracts["disconnected_in_flood"] = tracts.flood_disrupted_min.isna()
        tracts["reroute_penalty_min"] = np.where(~tracts.disconnected_in_flood, np.maximum(0, tracts.flood_disrupted_min - tracts.baseline_min), np.nan)
    else:
        tracts["flood_disrupted_min"] = np.nan
        tracts["disconnected_in_flood"] = False
        tracts["reroute_penalty_min"] = np.nan
    tracts["zvh_quartile"] = pd.qcut(tracts.zero_vehicle_pct.rank(method="first"), 4, labels=["Q1 (Lowest)", "Q2", "Q3", "Q4 (Highest)"])
    columns = ["GEOID", "TRACTCE", "zone", "population", "total_households", "zero_vehicle_households", "zero_vehicle_pct", "zvh_quartile", "baseline_min", "mod_congestion_min", "sev_congestion_min", "flood_disrupted_min", "reroute_penalty_min", "disconnected_in_flood"]
    tracts[columns].to_csv(ROOT / "data/processed/tract_accessibility_results.csv", index=False)
    return tracts


def summarize_and_plot(gdf, shelters):
    print("[6/6] Creating summary tables and 300-DPI figures...")
    total_pop = gdf.population.sum()
    rows = []
    flood_available = gdf.flood_disrupted_min.notna().any()
    for zone, group in gdf.groupby("zone", observed=True):
        row = {"table": "Zone summary", "group": zone, "tracts_n": len(group), "population": int(group.population.sum()), "baseline_median_min": round(group.baseline_min.median(), 2), "baseline_mean_min": round(group.baseline_min.mean(), 2)}
        if flood_available:
            reachable = group[~group.disconnected_in_flood]
            isolated = group[group.disconnected_in_flood]
            row.update({"flood_reachable_mean_min": round(reachable.flood_disrupted_min.mean(), 2), "mean_reroute_penalty_min": round(reachable.reroute_penalty_min.mean(), 2), "disconnected_tracts": len(isolated), "disconnected_pop": int(isolated.population.sum())})
        rows.append(row)
    county_row = {"table": "Zone summary", "group": "Orange County Total", "tracts_n": len(gdf), "population": int(total_pop), "baseline_median_min": round(gdf.baseline_min.median(), 2), "baseline_mean_min": round(gdf.baseline_min.mean(), 2)}
    if flood_available:
        reach = gdf[~gdf.disconnected_in_flood]
        disconnected = gdf[gdf.disconnected_in_flood]
        county_row.update({"flood_reachable_mean_min": round(reach.flood_disrupted_min.mean(), 2), "mean_reroute_penalty_min": round(reach.reroute_penalty_min.mean(), 2), "disconnected_tracts": len(disconnected), "disconnected_pop": int(disconnected.population.sum())})
    rows.append(county_row)
    scenarios = [("Baseline", gdf.baseline_min, gdf.baseline_min.isna()), ("Moderate congestion", gdf.mod_congestion_min, gdf.mod_congestion_min.isna()), ("Severe congestion", gdf.sev_congestion_min, gdf.sev_congestion_min.isna())]
    if flood_available:
        scenarios.append(("Flood disruption", gdf.flood_disrupted_min, gdf.flood_disrupted_min.isna()))
    for label, minutes, missing in scenarios:
        over15 = (minutes > 15) | missing
        over20 = (minutes > 20) | missing
        rows.append({"table": "Scenario thresholds", "group": label, "tracts_gt15": int(over15.sum()), "pop_gt15": int(gdf.loc[over15, "population"].sum()), "pct_pop_gt15": round(gdf.loc[over15, "population"].sum() / total_pop * 100, 2), "tracts_gt20": int(over20.sum()), "pop_gt20": int(gdf.loc[over20, "population"].sum()), "pct_pop_gt20": round(gdf.loc[over20, "population"].sum() / total_pop * 100, 2), "disconnected_tracts": int(missing.sum()), "disconnected_pop": int(gdf.loc[missing, "population"].sum())})
    for quartile, group in gdf.groupby("zvh_quartile", observed=False):
        row = {"table": "Zero-vehicle quartiles", "group": str(quartile), "tracts_n": len(group), "zvh_min_pct": round(group.zero_vehicle_pct.min(), 2), "zvh_max_pct": round(group.zero_vehicle_pct.max(), 2), "population": int(group.population.sum()), "baseline_mean_min": round(group.baseline_min.mean(), 2)}
        if flood_available:
            reachable = group[~group.disconnected_in_flood]
            row.update({"mean_reroute_penalty_min": round(reachable.reroute_penalty_min.mean(), 2), "disconnected_tracts": int(group.disconnected_in_flood.sum())})
        rows.append(row)
    pd.DataFrame(rows).to_csv(ROOT / "outputs/summary_tables.csv", index=False)
    public = shelters[shelters.general_public_eligible.astype(bool)]
    fig, ax = plt.subplots(figsize=(9, 7), dpi=300)
    gdf.plot(column="baseline_min", cmap="YlOrRd", legend=True, legend_kwds={"label": "Baseline shortest drive time (min)", "shrink": 0.75}, edgecolor="gray", linewidth=0.2, ax=ax)
    ax.scatter(public.geocoded_lon, public.geocoded_lat, c="navy", marker="^", s=36, label=f"Public shelters (n={len(public)})", zorder=5)
    ax.set_title("Baseline Shortest-Path Drive Time to Public Shelters (Orange County, FL)")
    ax.legend(loc="lower left")
    ax.axis("off")
    plt.tight_layout()
    fig.savefig(ROOT / "figures/fig1_baseline_accessibility.png", dpi=300)
    plt.close(fig)
    if flood_available:
        fig, ax = plt.subplots(figsize=(9, 7), dpi=300)
        reachable_plot = gdf[~gdf.disconnected_in_flood]
        if not reachable_plot.empty:
            reachable_plot.plot(column="reroute_penalty_min", cmap="Purples", legend=True, legend_kwds={"label": "Reroute penalty (minutes)", "shrink": 0.75}, edgecolor="gray", linewidth=0.2, ax=ax)
        disconnected_plot = gdf[gdf.disconnected_in_flood]
        if not disconnected_plot.empty:
            disconnected_plot.plot(color="crimson", edgecolor="black", linewidth=0.3, ax=ax, label="Disconnected tracts")
        ax.scatter(public.geocoded_lon, public.geocoded_lat, c="navy", marker="^", s=36, label="Public shelters", zorder=5)
        ax.set_title("Hypothetical Flood-Exposure Disruption: Reroute Delays and Isolated Tracts")
        ax.legend(loc="lower left")
        ax.axis("off")
        plt.tight_layout()
        fig.savefig(ROOT / "figures/fig2_flood_disruption.png", dpi=300)
        plt.close(fig)
    else:
        print("  Skipping flood disruption figure: FEMA data unavailable for this run.")
    fig, ax = plt.subplots(figsize=(8, 5), dpi=300)
    stats = gdf.groupby("zvh_quartile", observed=False)[["baseline_min", "mod_congestion_min", "sev_congestion_min"]].mean()
    stats.plot(kind="bar", ax=ax, edgecolor="black", width=0.72)
    ax.set_title("Mean Shelter Drive Time Across Zero-Vehicle Household Quartiles")
    ax.set_ylabel("Mean travel time (minutes)")
    ax.set_xlabel("Zero-vehicle household quartile")
    ax.tick_params(axis="x", rotation=15)
    ax.legend(["Baseline", "Moderate", "Severe"])
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    fig.savefig(ROOT / "figures/fig3_zero_vehicle_comparison.png", dpi=300)
    plt.close(fig)
    print("  Exported summary tables and three figures.")
    import geopandas, networkx, numpy, pandas, requests, matplotlib, shapely, osmnx
    run_info = {
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_access_times_utc": SOURCE_ACCESS_TIMES,
        "software_versions": {"python": sys.version.split()[0], "geopandas": geopandas.__version__, "networkx": networkx.__version__, "numpy": numpy.__version__, "pandas": pandas.__version__, "requests": requests.__version__, "matplotlib": matplotlib.__version__, "shapely": shapely.__version__, "osmnx": osmnx.__version__},
        "analysis_county": "Orange County, Florida (FIPS 12095)",
        "acs_vintage": "2023 ACS 5-year estimates",
        "tiger_line_vintage": "2023",
        "scenarios": ["baseline_free_flow", "moderate_congestion_75pct_speed", "severe_congestion_50pct_speed"] + (["fema_flood_zone_edge_removal"] if flood_available else []),
        "fema_flood_scenario_status": "included" if flood_available else "omitted_due_to_external_service_failure",
        "flood_test_note": "Hypothetical mapped flood-zone edge removal (A, AE, AH, AO, AR, A99, V, VE), not a storm forecast or actual closure map.",
        "census_api_key_used": bool(os.environ.get("CENSUS_API_KEY", "").strip()),
        "output_files": ["outputs/summary_tables.csv", "data/processed/tract_accessibility_results.csv", "figures/fig1_baseline_accessibility.png", "figures/fig3_zero_vehicle_comparison.png"] + (["figures/fig2_flood_disruption.png"] if flood_available else []),
    }
    with open(ROOT / "outputs/run_metadata.json", "w", encoding="utf-8") as fp:
        json.dump(run_info, fp, indent=2)


def main():
    print("DEPRECATED: The live road-network/FEMA workflow is retired due repeated external service failures.")
    print("Use the offline straight-line distance model: python scripts/distance_accessibility_model.py")
    return
    parser = argparse.ArgumentParser(description="Archived Orange County shelter accessibility model")
    parser.add_argument("--geocode-only", action="store_true", help="Geocode shelters for manual review, then stop")
    parser.add_argument("--use-geocoded", action="store_true", help="Run analysis using previously reviewed shelters_geocoded.csv")
    args = parser.parse_args()
    if args.geocode_only and args.use_geocoded:
        parser.error("Choose either --geocode-only or --use-geocoded, not both.")
    if args.use_geocoded:
        shelters = pd.read_csv(ROOT / "data/processed/shelters_geocoded.csv")
        required_geo = {"geocoded_lat", "geocoded_lon", "general_public_eligible"}
        missing_geo = required_geo - set(shelters.columns)
        if missing_geo:
            raise ValueError(f"Reviewed geocoded shelter CSV missing columns: {sorted(missing_geo)}")
        if shelters[["geocoded_lat", "geocoded_lon"]].isna().any().any():
            raise ValueError("Geocoded shelter CSV contains missing coordinates; correct before analysis.")
        if not shelters.geocoded_lat.between(24, 32).all() or not shelters.geocoded_lon.between(-88, -79).all():
            raise ValueError("Shelter coordinates appear outside Florida bounds; review geocoding file.")
    else:
        shelters = geocode_shelters()
        print("\nGeocoding step finished. Open data/processed/shelters_geocoded.csv and manually verify every match.")
        print("Correct any coordinates if needed, then run: python run_accessibility_model.py --use-geocoded")
        return
    tracts = fetch_tracts_and_acs()
    graph = build_road_graph()
    flood_edges = identify_flood_exposed_edges(graph)
    results = route_scenarios(graph, tracts, shelters, flood_edges)
    summarize_and_plot(results, shelters)
    print("Model run completed. Review all generated outputs before interpreting or publishing.")


if __name__ == "__main__":
    main()
