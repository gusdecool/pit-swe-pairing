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
HISTORY_FILE = ROOT / "data" / "fire" / "daily_fire_counts.csv"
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

    Returns each detection once (from its latest download) and the number per day.
    A day that no download covers is missing (NA), which is different from a day with 0 fires.
    """
    downloads = [download_date(f) for f in sorted(feed_dir.glob("fires_*.csv"))]
    rows = load_downloads(feed_dir).drop_duplicates(KEY, keep="last")
    detections = rows.drop(columns="downloaded").sort_values(KEY, ignore_index=True)

    days = pd.date_range(detections.acq_date.min(), max(downloads))
    daily = pd.to_datetime(detections.acq_date).value_counts().reindex(days, fill_value=0).astype("Int64")
    covered = [any(0 <= (download - day.date()).days < WINDOW_DAYS for download in downloads) for day in days]
    daily[~np.array(covered)] = pd.NA
    return detections, daily.rename("count")


def load_history(path: Path = HISTORY_FILE) -> pd.Series:
    """Return the long daily fire counts. This is a separate dataset that does not match the feed."""
    return pd.read_csv(path, parse_dates=["day"]).set_index("day")["count"]


def feed_statistics(detections: pd.DataFrame, daily: pd.Series) -> dict:
    """Summarise the feed and test whether the daily count or the confidence differs between groups."""
    known = daily.dropna().astype(int)
    months = [counts for _, counts in known["2026-01-01":].groupby(known["2026-01-01":].index.month)]
    satellites = [group.confidence for _, group in detections.groupby("satellite")]
    return {
        "detections": len(detections),
        "daily": stats.describe(known.to_numpy()),
        "frp_confidence": stats.spearmanr(detections.frp, detections.confidence),
        "satellite_confidence": stats.mannwhitneyu(*satellites),
        "daily_by_month": stats.kruskal(*months),
    }


def full_years(history: pd.Series, rule: str) -> pd.DataFrame:
    """Return totals as a year x period table (rule "MS" for months, "QS" for quarters), complete years only."""
    complete = history.groupby(history.index.year).filter(lambda year: len(year) >= 365)
    totals = complete.resample(rule).sum()
    period = totals.index.month if rule == "MS" else totals.index.quarter
    return pd.DataFrame({"year": totals.index.year, "period": period, "count": totals.to_numpy()}).pivot(
        index="year", columns="period", values="count")


def period_correlation(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Spearman correlation between periods across years, with p-values corrected for testing many pairs.

    Returns (rho, adjusted p); the diagonal of the p table is NaN.
    """
    rho = table.corr(method="spearman")
    pairs = [(a, b) for i, a in enumerate(table.columns) for b in table.columns[i + 1:]]
    raw = [stats.spearmanr(table[a], table[b]).pvalue for a, b in pairs]
    adjusted = pd.DataFrame(np.nan, index=rho.index, columns=rho.columns)
    for (a, b), p in zip(pairs, stats.false_discovery_control(raw)):
        adjusted.loc[a, b] = adjusted.loc[b, a] = p
    return rho, adjusted


def anomaly_correlation(history: pd.Series, lags: tuple[int, ...] = (1, 2, 3)) -> dict:
    """Test whether an unusually busy month is followed by another one, once the usual season is removed."""
    monthly = history.resample("MS").sum()
    anomaly = monthly - monthly.groupby(monthly.index.month).transform("mean")
    return {lag: stats.spearmanr(anomaly.iloc[:-lag], anomaly.iloc[lag:]) for lag in lags}


def history_statistics(history: pd.Series) -> dict:
    """Seasonality and correlation results for months and quarters."""
    result = {}
    for name, rule in (("month", "MS"), ("quarter", "QS")):
        table = full_years(history, rule)
        rho, p = period_correlation(table)
        result[name] = {"table": table, "season": stats.kruskal(*[table[c] for c in table]), "rho": rho, "p": p}
    result["lags"] = anomaly_correlation(history)
    return result


def main() -> None:
    """Print the statistics and write the plots."""
    detections, daily = rebuild_fire_incidents()
    feed = feed_statistics(detections, daily)
    print(f"Feed: {feed['detections']} detections; per covered day mean {feed['daily'].mean:.2f}, "
          f"max {feed['daily'].minmax[1]}; days without data {int(daily.isna().sum())}")
    print(f"  daily count differs between Jan, Feb, Mar: p={feed['daily_by_month'].pvalue:.2f}")
    print(f"  confidence differs between satellites:     p={feed['satellite_confidence'].pvalue:.2f}")
    print(f"  FRP vs confidence: rho={feed['frp_confidence'].statistic:.2f}, p={feed['frp_confidence'].pvalue:.2f}")

    history = history_statistics(load_history())
    for name in ("month", "quarter"):
        part = history[name]
        significant = int((part["p"] < 0.05).sum().sum() // 2)
        print(f"History, {name}: season effect p={part['season'].pvalue:.1g}; "
              f"{significant} of {len(part['rho']) * (len(part['rho']) - 1) // 2} pairs correlate (adjusted p<0.05)")
    for lag, r in history["lags"].items():
        print(f"  unusual month vs {lag} month(s) later: rho={r.statistic:.2f}, p={r.pvalue:.3g}")

    out = ROOT / "map" / "stats.html"
    write_report(history, out)
    print(f"Plots -> {out}")


if __name__ == "__main__":
    main()
