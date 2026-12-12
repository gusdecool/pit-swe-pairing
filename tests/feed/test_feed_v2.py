import pandas as pd

from feed.feed_v2 import full_years, period_correlation, rebuild_fire_incidents

HEADER = "latitude,longitude,acq_date,acq_time,satellite,confidence,frp,version\n"


def download(folder, day: str, *rows: str) -> None:
    """Write one download file holding the given CSV rows."""
    (folder / f"fires_{day}.csv").write_text(HEADER + "".join(row + "\n" for row in rows))


def test_repeated_detections_count_once(tmp_path):
    row = "-10.1,90.2,2026-01-01,0615,Terra,90,10.0,6.1NRT"
    download(tmp_path, "2026-01-01", row)
    download(tmp_path, "2026-01-02", row)

    detections, daily = rebuild_fire_incidents(tmp_path)

    assert len(detections) == 1
    assert daily.tolist() == [1, 0]


def test_days_no_download_covers_are_missing_not_zero(tmp_path):
    download(tmp_path, "2026-01-01", "-10.1,90.2,2026-01-01,0615,Terra,90,10.0,6.1NRT")
    download(tmp_path, "2026-01-15")

    _, daily = rebuild_fire_incidents(tmp_path)

    assert pd.isna(daily["2026-01-05"])
    assert daily["2026-01-09"] == 0


def test_period_correlation_finds_quarters_that_move_together():
    days = pd.date_range("2017-01-01", "2025-12-31")
    history = pd.Series([day.year - 2016 if day.month in (1, 4) and day.day == 1 else 0 for day in days], index=days)

    rho, p = period_correlation(full_years(history, "QS")[[1, 2]])

    assert rho.loc[1, 2] == 1
    assert p.loc[1, 2] < 0.05
