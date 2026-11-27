from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
res = pd.read_csv(ROOT / "data/processed/tract_accessibility_results.csv")
summary = pd.read_csv(ROOT / "outputs/summary_tables.csv")
required = {"GEOID","population","baseline_min","mod_congestion_min","sev_congestion_min","flood_disrupted_min","disconnected_in_flood","zero_vehicle_pct","zvh_quartile"}
assert required.issubset(res.columns), f"Missing output columns: {required-set(res.columns)}"
assert len(res) >= 200, f"Unexpectedly low tract count: {len(res)}"
assert res.GEOID.nunique() == len(res), "Duplicate tract GEOIDs"
assert res.population.notna().all() and (res.population >= 0).all(), "Invalid population"
assert res[["baseline_min","mod_congestion_min","sev_congestion_min"]].notna().all().all(), "Missing baseline/congestion route"
assert (res.mod_congestion_min >= res.baseline_min-1e-9).all(), "Moderate congestion improved a route"
assert (res.sev_congestion_min >= res.mod_congestion_min-1e-9).all(), "Severe congestion improved a route"
connected = res.flood_disrupted_min.notna()
assert (res.loc[connected,"flood_disrupted_min"] >= res.loc[connected,"baseline_min"]-1e-9).all(), "Flood disruption improved a route"
assert res.zvh_quartile.notna().all(), "Quartile missing"
assert res.zero_vehicle_pct.between(0,100).all(), "Zero vehicle percentage out of bounds"
assert summary.shape[0] >= 7, f"Summary table incomplete: {summary.shape[0]} rows"
for f in ["figures/fig1_baseline_accessibility.png","figures/fig2_flood_disruption.png","figures/fig3_zero_vehicle_comparison.png"]:
    assert (ROOT/f).exists() and (ROOT/f).stat().st_size > 10000, f"Missing/small figure: {f}"
meta = json.loads((ROOT/"outputs/run_metadata.json").read_text())
assert meta.get("completed_at_utc"), "Missing run timestamp"
print(f"QA PASS: {len(res)} tracts; {int(res.population.sum()):,} residents; {connected.sum()} flood-connected; {len(summary)} summary rows.")
