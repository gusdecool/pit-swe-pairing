import pandas as pd

from feed.feed_v2 import period_summary, rebuild_fire_incidents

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


def test_duplicate_keeps_highest_confidence_then_latest_download(tmp_path):
    row = "-10.1,90.2,2026-01-01,0615,Terra,{},{},6.1NRT"
    download(tmp_path, "2026-01-01", row.format(90, 1.0))
    download(tmp_path, "2026-01-02", row.format(90, 2.0))
    download(tmp_path, "2026-01-03", row.format(50, 3.0))

    detections, _ = rebuild_fire_incidents(tmp_path)

    assert detections[["confidence", "frp"]].values.tolist() == [[90, 2.0]]


def test_days_no_download_covers_are_missing_not_zero(tmp_path):
    download(tmp_path, "2026-01-01", "-10.1,90.2,2026-01-01,0615,Terra,90,10.0,6.1NRT")
    download(tmp_path, "2026-01-15")

    _, daily = rebuild_fire_incidents(tmp_path)

    assert pd.isna(daily["2026-01-05"])
    assert daily["2026-01-09"] == 0


def test_period_summary_leaves_days_without_data_out_of_the_average():
    days = pd.date_range("2026-01-31", "2026-02-02")
    daily = pd.Series([2, pd.NA, 4], index=days, dtype="Int64")

    table = period_summary(daily, "M")

    assert table.days_with_data.tolist() == [1, 1]
    assert table.calendar_days.tolist() == [31, 28]
    assert table.per_day.tolist() == [2.0, 4.0]
