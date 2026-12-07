from datetime import date, datetime, time, timezone

from feed.models import Detection, Snapshot


def detection(
    day: str = "2026-03-07",
    at: str = "06:15",
    confidence: int = 90,
    latitude: float = -10.1,
    longitude: float = 90.2,
    satellite: str = "Terra",
    frp: float = 10.0,
    version: str = "6.1NRT",
) -> Detection:
    return Detection(
        latitude=latitude,
        longitude=longitude,
        acq_date=date.fromisoformat(day),
        acq_time=time.fromisoformat(at),
        satellite=satellite,
        confidence=confidence,
        frp=frp,
        version=version,
    )


def snapshot(downloaded: str, detections: list[Detection]) -> Snapshot:
    """A file downloaded on that day, at 14:00 UTC."""
    return Snapshot(
        downloaded_at=datetime.combine(
            date.fromisoformat(downloaded), time(14, 0), tzinfo=timezone.utc
        ),
        detections=tuple(detections),
    )


def test_setup_works():
    snapshot_file = snapshot(downloaded="2026-03-09", detections=[detection(day="2026-03-07")])

    assert snapshot_file.detections[0].acq_date == date(2026, 3, 7)
