"""Rebuild the fire data from the daily downloads and report statistics on it.

Run with `python -m feed.feed_v2`; it prints the statistics and writes the plots to map/stats.html.
"""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from feed.plot import write_report

ROOT = Path(__file__).resolve().parents[2]
FEED_DIR = ROOT / "data" / "feed"
KEY = ["acq_date", "acq_time", "satellite", "latitude", "longitude"]
# Explicit types, so that a header-only file does not turn every column into a generic one.
DTYPES = {"latitude": float, "longitude": float, "acq_date": str, "acq_time": str, "satellite": str,
          "confidence": int, "frp": float, "version": str}
WINDOW_DAYS = 7  # each download holds the detections of its own day and the 6 before it


def download_date(path: Path) -> date:
    """Return the day a file was downloaded, taken from its name."""
    return date.fromisoformat(path.stem.removeprefix("fires_"))


def load_downloads(feed_dir: Path = FEED_DIR) -> pd.DataFrame:
    """Return every row of every download, oldest download first, with its download date."""
    frames = [pd.read_csv(f, dtype=DTYPES).assign(downloaded=download_date(f))
              for f in sorted(feed_dir.glob("fires_*.csv"))]
    return pd.concat(frames, ignore_index=True)


def rebuild_fire_incidents(feed_dir: Path = FEED_DIR) -> tuple[pd.DataFrame, pd.Series]:
    """Rebuild the correct fire data for the project from the downloaded files.

    Returns each detection once (highest confidence, then latest download) and the number per day.
    A day that no download covers is missing (NA), which is different from a day with 0 fires.
    """
    downloads = [download_date(f) for f in sorted(feed_dir.glob("fires_*.csv"))]
    # Of the copies of a detection, keep the highest confidence; on a tie, the latest download.
    rows = load_downloads(feed_dir).sort_values(["confidence", "downloaded"]).drop_duplicates(KEY, keep="last")
    detections = rows.drop(columns="downloaded").sort_values(KEY, ignore_index=True)

    days = pd.date_range(detections.acq_date.min(), max(downloads))
    daily = pd.to_datetime(detections.acq_date).value_counts().reindex(days, fill_value=0).astype("Int64")
    covered = [any(0 <= (download - day.date()).days < WINDOW_DAYS for download in downloads) for day in days]
    daily[~np.array(covered)] = pd.NA
    return detections, daily.rename("count")


def period_summary(daily: pd.Series, freq: str) -> pd.DataFrame:
    """Total the daily counts per month ("M") or quarter ("Q").

    Gives the calendar days in the period, the days with data, the detections and the mean per day with data.
    """
    grouped = daily.groupby(daily.index.to_period(freq))
    table = pd.DataFrame({"days_with_data": grouped.count(), "detections": grouped.sum()})
    table.insert(0, "calendar_days", [(period.end_time - period.start_time).days + 1 for period in table.index])
    table["per_day"] = table.detections.astype(float) / table.days_with_data
    return table


def feed_statistics(detections: pd.DataFrame, daily: pd.Series) -> dict:
    """Summarise the feed and test whether the daily count changes by month or over time."""
    known = daily.dropna().astype(int)
    # December is left out of the month test: the feed only holds its last 6 days.
    months = [counts for _, counts in known["2026-01-01":].groupby(known["2026-01-01":].index.month)]
    satellites = [group.confidence for _, group in detections.groupby("satellite")]
    return {
        "detections": len(detections),
        "daily": stats.describe(known.to_numpy()),
        "month": period_summary(daily, "M"),
        "quarter": period_summary(daily, "Q"),
        "daily_by_month": stats.kruskal(*months),
        "trend": stats.spearmanr(np.arange(len(daily))[daily.notna()], known),
        "satellite_confidence": stats.mannwhitneyu(*satellites),
        "frp_confidence": stats.spearmanr(detections.frp, detections.confidence),
    }


def main() -> None:
    """Print the statistics and write the plots."""
    detections, daily = rebuild_fire_incidents()
    feed = feed_statistics(detections, daily)
    print(f"Feed: {feed['detections']} detections; per day with data mean {feed['daily'].mean:.2f}, "
          f"max {feed['daily'].minmax[1]}; days without data {int(daily.isna().sum())}")
    for name in ("month", "quarter"):
        print(f"\nBy {name}:\n{feed[name].round(2).to_string()}")
    print(f"\ndaily count differs between Jan, Feb, Mar: p={feed['daily_by_month'].pvalue:.2f}")
    print(f"daily count trend over time: rho={feed['trend'].statistic:.2f}, p={feed['trend'].pvalue:.2f}")
    print(f"confidence differs between satellites:     p={feed['satellite_confidence'].pvalue:.2f}")
    print(f"FRP vs confidence: rho={feed['frp_confidence'].statistic:.2f}, p={feed['frp_confidence'].pvalue:.2f}")

    out = ROOT / "map" / "stats.html"
    write_report(feed, out)
    print(f"Plots -> {out}")


if __name__ == "__main__":
    main()
