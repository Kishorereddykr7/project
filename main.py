import io
import os
import pickle
import sqlite3
import sys
import urllib.request
from pathlib import Path

import pandas as pd

DATA_PATH = Path("weather.data")
DB_PATH = Path("weather.db")

RAW_URL = "https://raw.githubusercontent.com/reubenfirmin/interview_data/master/weather.data"
API_URL = "https://api.github.com/repos/reubenfirmin/interview_data/contents/weather.data"

def looks_like_html(b: bytes) -> bool:
    sniff = b.strip()[:100].lower()
    return sniff.startswith(b"<") or b"<html" in sniff or b"<!doctype html" in sniff

def download(url: str, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req) as r:
        return r.read()

def ensure_pickle_file(path: Path) -> None:
    need_dl = True
    if path.exists():
        head = path.read_bytes()[:256]
        need_dl = looks_like_html(head)

    content = b""
    if need_dl:
        try:
            print("Downloading (raw) …")
            content = download(RAW_URL)
        except Exception as e:
            print("Raw download failed:", e)

        if not content or looks_like_html(content):
            try:
                print("Downloading (GitHub API, raw accept) …")
                content = download(API_URL, headers={"Accept": "application/vnd.github.v3.raw"})
            except Exception as e:
                print("API download failed:", e)

        if not content or looks_like_html(content):
            sys.exit("Could not retrieve binary pickle (still HTML). Check network restrictions.")

        try:
            pickle.load(io.BytesIO(content))
        except Exception as e:
            sys.exit(f"Downloaded file is not a valid pickle: {e}")

        path.write_bytes(content)
        print(f"Wrote {path} ({len(content):,} bytes)")
    else:
        print(f"{path} already present and not HTML. Using it.")

def load_pickle(path: Path):
    with open(path, "rb") as f:
        return pickle.load(f)

def flatten(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        date = r.get("Date", {})
        st = r.get("Station", {})
        d = r.get("Data", {})
        t = (d or {}).get("Temperature", {})
        w = (d or {}).get("Wind", {})
        rows.append({
            "date": date.get("Full"),
            "year": date.get("Year"),
            "month": date.get("Month"),
            "week_of": date.get("Week of"),
            "station_code": st.get("Code"),
            "station_city": st.get("City"),
            "station_state": st.get("State"),
            "station_location": st.get("Location"),
            "precipitation": d.get("Precipitation"),
            "temp_avg": t.get("Avg Temp"),
            "temp_max": t.get("Max Temp"),
            "temp_min": t.get("Min Temp"),
            "wind_dir": w.get("Direction"),
            "wind_spd": w.get("Speed"),
        })
    df = pd.DataFrame(rows)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df

def write_sqlite(df: pd.DataFrame, db_path: Path, table: str = "weather"):
    conn = sqlite3.connect(db_path)
    df.to_sql(table, conn, if_exists="replace", index=False)
    conn.close()
    print(f"Wrote {len(df):,} rows to {db_path} (table '{table}')")

def main():
    ensure_pickle_file(DATA_PATH)
    records = load_pickle(DATA_PATH)
    if not isinstance(records, list):
        sys.exit(f"Unexpected top-level type: {type(records)} (expected list)")
    print(f"Loaded {len(records):,} records from pickle")

    df = flatten(records)
    print("Preview:")
    print(df.head())

    write_sqlite(df, DB_PATH)

if __name__ == "__main__":
    main()