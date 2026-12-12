"""Show every unique fire detection from data/feed on an OpenStreetMap map (map/index.html), one day at a time."""

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
KEY = ["acq_date", "acq_time", "satellite", "latitude", "longitude"]
# Lowest FRP in MW, dot color (warm, to stand out on blue water) and legend label.
BINS = [(0, "#f5a623", "under 15 MW"), (15, "#eb6834", "15 to 30 MW"),
        (30, "#c62f2f", "30 to 45 MW"), (45, "#6e0f14", "45 MW and over")]


def feed_files() -> list[Path]:
    """Return the daily download files, oldest first."""
    return sorted((ROOT / "data" / "feed").glob("fires_*.csv"))


def load_detections() -> pd.DataFrame:
    """Return one row per detection; the daily files repeat each one for up to 7 days."""
    files = feed_files()
    rows = pd.concat([pd.read_csv(f, dtype={"acq_time": str}) for f in files], ignore_index=True)
    return rows.drop_duplicates(KEY).sort_values(KEY)


def build_days(df: pd.DataFrame, downloads: list[date]) -> list[dict]:
    """Return every calendar day in order, with its detections and their average position.

    A day is "covered" if a download taken on it or up to 6 days later exists; an uncovered day is unknown, not quiet.
    A "provisional" day can still gain detections from downloads after the last one.
    """
    by_day = {day: rows for day, rows in df.groupby("acq_date")}
    first, last = date.fromisoformat(min(by_day)), max(downloads)
    days = []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        rows = by_day.get(day.isoformat())
        days.append({
            "date": day.isoformat(),
            "covered": any(0 <= (download - day).days <= 6 for download in downloads),
            "provisional": (last - day).days < 6,
            "fires": [] if rows is None else rows.to_dict("records"),
            "center": None if rows is None else [rows.latitude.mean(), rows.longitude.mean()],
        })
    return days


def main() -> None:
    """Write map/index.html with the current detections embedded."""
    downloads = [date.fromisoformat(f.stem.removeprefix("fires_")) for f in feed_files()]
    days = build_days(load_detections(), downloads)
    template = (ROOT / "map" / "template.html").read_text(encoding="utf-8")
    page = template.replace("__DAYS__", json.dumps(days)).replace("__BINS__", json.dumps(BINS))
    out = ROOT / "map" / "index.html"
    out.write_text(page, encoding="utf-8")
    print(f"{sum(len(d['fires']) for d in days)} detections over {len(days)} days -> {out}")


if __name__ == "__main__":
    main()
