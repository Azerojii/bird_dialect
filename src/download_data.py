"""download_data.py

Queries the Xeno-canto API for white-crowned sparrow recordings,
filters them by quality and region, downloads MP3s, and saves a metadata CSV.
"""

import time
import requests
import pandas as pd
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    SPECIES_QUERY, QUALITY_FILTER, DIALECT_REGIONS,
    RAW_DIR, METADATA_CSV,
)


def query_xeno_canto(species_query, page, api_key=None):
    """Hit the Xeno-canto API and return the parsed JSON for one page."""
    # v3 requires an API key; fall back to v2 if no key is provided
    if api_key:
        url = f"https://xeno-canto.org/api/3/recordings?query={species_query}&page={page}&key={api_key}"
    else:
        url = f"https://xeno-canto.org/api/2/recordings?query={species_query}&page={page}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.json()


def is_in_any_dialect_region(lat, lon):
    """Return the region name if (lat, lon) falls inside a bounding box, else None."""
    if lat == 0.0 and lon == 0.0:
        return None

    for name, bounds in DIALECT_REGIONS.items():
        if (bounds["lat_min"] <= lat <= bounds["lat_max"]
                and bounds["lon_min"] <= lon <= bounds["lon_max"]):
            return name
    return None


def download_audio_file(recording, output_dir):
    """Download a single MP3 from Xeno-canto. Returns the saved path or None."""
    filename = f"XC{recording['id']}.mp3"
    filepath = Path(output_dir) / filename

    # skip if we already grabbed this one
    if filepath.exists():
        return filepath

    download_url = "https:" + recording["file"]
    try:
        resp = requests.get(download_url, stream=True, timeout=60)
        resp.raise_for_status()
        with open(filepath, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        return filepath
    except Exception as e:
        print(f"  failed to download XC{recording['id']}: {e}")
        return None


def main():
    """Pull recordings from Xeno-canto, filter, download, and build metadata.csv."""
    print("querying Xeno-canto for", SPECIES_QUERY.replace("+", " "), "...")

    # grab the first page to find out how many pages there are
    first_page = query_xeno_canto(SPECIES_QUERY, 1)
    num_pages = first_page["numPages"]
    total = first_page["numRecordings"]
    print(f"found {total} recordings across {num_pages} pages")

    # collect all recordings across pages
    all_recordings = first_page["recordings"]
    for page_num in range(2, num_pages + 1):
        time.sleep(1)  # be polite to the API
        data = query_xeno_canto(SPECIES_QUERY, page_num)
        all_recordings.extend(data["recordings"])
        print(f"  fetched page {page_num}/{num_pages}")

    # filter recordings
    kept = []
    for rec in all_recordings:
        # quality gate
        if rec.get("q") not in QUALITY_FILTER:
            continue

        # valid coordinates
        try:
            lat = float(rec.get("lat", 0))
            lon = float(rec.get("lng", 0))
        except (ValueError, TypeError):
            continue
        if lat == 0.0 and lon == 0.0:
            continue

        # must be a song, not a call
        rec_type = rec.get("type", "")
        if "song" not in rec_type.lower():
            continue

        # must land inside one of our dialect boxes
        region = is_in_any_dialect_region(lat, lon)
        if region is None:
            continue

        kept.append({
            "xc_id": rec["id"],
            "species": rec.get("sp", ""),
            "subspecies": rec.get("ssp", ""),
            "latitude": lat,
            "longitude": lon,
            "country": rec.get("cnt", ""),
            "location": rec.get("loc", ""),
            "quality": rec.get("q", ""),
            "type": rec_type,
            "duration": rec.get("length", ""),
            "date": rec.get("date", ""),
            "dialect_region": region,
            "filename": f"XC{rec['id']}.mp3",
            "download_url": "https:" + rec["file"],
        })

    print(f"kept {len(kept)} recordings after filtering")

    # per-region breakdown
    region_counts = {}
    for r in kept:
        region_counts[r["dialect_region"]] = region_counts.get(r["dialect_region"], 0) + 1
    for name, count in sorted(region_counts.items()):
        print(f"  {name}: {count}")

    # download the audio files
    print("downloading audio files ...")
    filepaths = []
    for i, rec in enumerate(kept):
        fp = download_audio_file(
            {"id": rec["xc_id"], "file": rec["download_url"].replace("https:", "")},
            RAW_DIR,
        )
        filepaths.append(str(fp) if fp else "")
        if (i + 1) % 50 == 0:
            print(f"  downloaded {i + 1}/{len(kept)}")
        time.sleep(0.5)

    # build and save the metadata CSV
    df = pd.DataFrame(kept)
    df["filepath"] = filepaths
    df = df[df["filepath"] != ""]  # drop failed downloads
    df.to_csv(METADATA_CSV, index=False)
    print(f"saved metadata for {len(df)} recordings to {METADATA_CSV}")


if __name__ == "__main__":
    main()
