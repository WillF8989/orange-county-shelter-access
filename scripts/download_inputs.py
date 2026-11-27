"""Download archived source inputs for Orange County shelter access project.
Requires a Census API key. Saves raw TIGER/Line and ACS files with retrieval metadata.
This script does not fetch OSM road graphs or FEMA flood polygons; those are retrieved by the model.
"""
from pathlib import Path
from datetime import datetime, timezone
import json, os
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

TIGER_URL = "https://www2.census.gov/geo/tiger/TIGER2023/TRACT/tl_2023_12_tract.zip"
ACS_URL = "https://api.census.gov/data/2023/acs/acs5"
ACS_PARAMS = {
    "get": "NAME,B01001_001E,B08201_001E,B08201_002E",
    "for": "tract:*",
    "in": "state:12 county:095",
}

def download_file(url, destination):
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    destination.write_bytes(response.content
    )
    return {"url": url, "bytes": destination.stat().st_size, "sha256": __import__("hashlib").sha256(destination.read_bytes()).hexdigest()}

def main():
    key = os.getenv("CENSUS_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set CENSUS_API_KEY in your environment before downloading ACS data.")
    sources = {}
    tiger_path = RAW / "tigerline_2023_tracts_fl.zip"
    print("Downloading TIGER/Line 2023 Florida tract file...")
    sources["tigerline"] = download_file(TIGER_URL, tiger_path)
    print("Fetching ACS 2023 5-year Orange County tract estimates...")
    params = dict(ACS_PARAMS)
    params["key"] = key
    response = requests.get(ACS_URL, params=params, timeout=120)
    response.raise_for_status()
    payload = response.json()
    if len(payload) < 2:
        raise RuntimeError("Census API returned no ACS records.")
    import csv
    acs_path = RAW / "acs_2023_5yr_orange_county_tract.csv"
    with acs_path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerows(payload)
    sources["acs"] = {
        "url": ACS_URL,
        "request_variables": ACS_PARAMS["get"],
        "geography": "tracts, Orange County, Florida (state 12, county 095)",
        "saved_file": str(acs_path.relative_to(ROOT)),
        "rows_including_header": len(payload),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": __import__("hashlib").sha256(acs_path.read_bytes()).hexdigest(),
    }
    metadata = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "tigerline": sources["tigerline"],
        "acs": sources["acs"],
        "notes": "Raw inputs are saved for reproducibility. Keep API key private; it is not written to files."
    }
    (RAW / "download_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("Done. Raw files saved under data/raw. Do not commit private API keys.")

if __name__ == "__main__":
    main()
