"""Geocode shelter addresses using the U.S. Census Bureau's public geocoder.
Writes a coordinate file and a review report. It does NOT certify shelter status.
"""
from pathlib import Path
import pandas as pd
import requests
import time

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "shelters_verified.csv"
OUT = ROOT / "data" / "processed" / "shelters_geocoded.csv"
REVIEW = ROOT / "data" / "processed" / "geocoding_review.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

def main():
    df = pd.read_csv(INPUT)
    rows = []
    for _, row in df.iterrows():
        address = f"{row.address}, {row.city}, {row.state} {row.zip}"
        params = {"address": address, "benchmark": "Public_AR_Current", "format": "json"}
        r = requests.get("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress", params=params, timeout=60)
        r.raise_for_status()
        matches = r.json().get("result", {}).get("addressMatches", [])
        if not matches:
            rows.append({**row.to_dict(), "geocoded_lat": None, "geocoded_lon": None, "matched_address": "", "match_type": "", "review_flag": "NO_MATCH"})
        else:
            match = matches[0]
            rows.append({**row.to_dict(), "geocoded_lat": match["coordinates"]["y"], "geocoded_lon": match["coordinates"]["x"], "matched_address": match.get("matchedAddress",""), "match_type": match.get("matchType",""), "review_flag": "MANUAL_REVIEW_REQUIRED"})
        time.sleep(0.2)
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    out[["shelter_id", "name", "address", "city", "state", "zip", "geocoded_lat", "geocoded_lon", "matched_address", "match_type", "review_flag"]].to_csv(REVIEW, index=False)
    print(f"Geocoded rows saved: {len(out)}; review matches manually before routing.")
    if out.geocoded_lat.isna().any():
        print("WARNING: Some addresses were unmatched. Fix those before using shelter coordinates.")

if __name__ == "__main__":
    main()
