from datetime import date

import pandas as pd
import pytest

from draw_map import build_days


def detections(*rows: tuple[str, float, float]) -> pd.DataFrame:
    """Detections given as (day, latitude, longitude)."""
    return pd.DataFrame(rows, columns=["acq_date", "latitude", "longitude"])


def test_build_days_lists_every_day_with_its_average_position():
    days = build_days(detections(("2026-01-01", -10.0, 90.1), ("2026-01-01", -10.2, 90.3)), [date(2026, 1, 2)])

    assert [d["date"] for d in days] == ["2026-01-01", "2026-01-02"]
    assert [len(d["fires"]) for d in days] == [2, 0]
    assert days[0]["center"] == pytest.approx([-10.1, 90.2])
    assert days[1]["center"] is None


def test_build_days_tells_unknown_days_from_quiet_days():
    days = build_days(detections(("2026-01-01", -10.0, 90.1)), [date(2026, 1, 1), date(2026, 1, 15)])

    covered = {d["date"]: d["covered"] for d in days}
    assert covered["2026-01-01"] is True
    assert covered["2026-01-05"] is False
    assert covered["2026-01-09"] is True
