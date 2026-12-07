from datetime import date

from fire.models import DailyCount


def daily(day: str, count: int = 0) -> DailyCount:
    return DailyCount(day=date.fromisoformat(day), count=count)


def test_setup_works():
    row = daily(day="2026-03-07", count=4)

    assert (row.day, row.count) == (date(2026, 3, 7), 4)
