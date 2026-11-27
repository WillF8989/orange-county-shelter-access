"""Download archived source inputs for Orange County shelter access project.
No API key is required for this basic ACS query; saves raw TIGER/Line and ACS files
with retrieval metadata. Retries transient Census API failures and logs diagnostics.
"""
from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import json
import time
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
    destination.write_bytes(response.content)
    return {
        "url": url,
        "bytes": destination.stat().st_size,
        "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
    }

def fetch_acs():
    headers = {
        "User-Agent": "OrangeCountyShelterAccessResearch/1.0 (public research data retrieval)",
        "Accept": "application/json",
    }
    last_error = None
    for attempt in range(1, 6):
        try:
            response = requests.get(ACS_URL, params=ACS_PARAMS, headers=headers, timeout=120)
            response.raise_for_status()
            print(f"ACS HTTP status: {response.status_code}; content-type: {response.headers.get('Content-Type')}; body bytes: {len(response.content)}")
            if not response.content.strip():
                raise RuntimeError(f"Census ACS API returned an empty body (HTTP {response.status_code}).")
            try:
                payload = response.json()
            except (requests.exceptions.JSONDecodeError, ValueError) as exc:
                excerpt = response.text[:300].replace("\\n", " ")
                raise RuntimeError(
                    f"Census ACS API returned non-JSON (HTTP {response.status_code}; "
                    f"content-type={response.headers.get('Content-Type')}; body preview={excerpt!r})"
                ) from exc
            if not isinstance(payload, list) or len(payload) < 2:
                raise RuntimeError(f"Census ACS API returned an unexpected payload: {str(payload)[:300]}")
            return payload, response.url
        except (requests.RequestException, RuntimeError) as exc:
            last_error = exc
            if attempt < 5:
                delay = min(5 * attempt, 25)
                print(f"ACS request attempt {attempt}/5 failed: {exc}. Retrying in {delay}s...")
                time.sleep(delay)
    raise RuntimeError(f"ACS request failed after 5 attempts. Last error: {last_error}")

def main():
    sources = {}
    tiger_path = RAW / "tigerline_2023_tracts_fl.zip"
    print("Downloading TIGER/Line 2023 Florida tract file...")
    sources["tigerline"] = download_file(TIGER_URL, tiger_path)

    print("Fetching ACS 2023 5-year Orange County tract estimates...")
    payload, requested_url = fetch_acs()
    acs_path = RAW / "acs_2023_5yr_orange_county_tract.csv"
    with acs_path.open("w", newline="", encoding="utf-8") as fp:
        csv.writer(fp).writerows(payload)
    sources["acs"] = {
        "url": ACS_URL,
        "request_url": requested_url,
        "request_variables": ACS_PARAMS["get"],
        "geography": "tracts, Orange County, Florida (state 12, county 095)",
        "saved_file": str(acs_path.relative_to(ROOT)),
        "rows_including_header": len(payload),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(acs_path.read_bytes()).hexdigest(),
    }
    metadata = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "tigerline": sources["tigerline"],
        "acs": sources["acs"],
        "notes": "Raw inputs are saved for reproducibility. No private API key is stored.",
    }
    (RAW / "download_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Done. ACS rows saved: {len(payload)-1} tracts. Raw files saved under data/raw.")

if __name__ == "__main__":
    main()
