from dataclasses import dataclass
from datetime import date, datetime, time


@dataclass(frozen=True)
class Detection:
    """One fire detection: one row of a downloaded file."""

    latitude: float
    longitude: float
    acq_date: date
    acq_time: time
    satellite: str
    confidence: int
    frp: float
    version: str


@dataclass(frozen=True)
class Snapshot:
    """One downloaded file: when we downloaded it, and its detections."""

    downloaded_at: datetime
    detections: tuple[Detection, ...]
