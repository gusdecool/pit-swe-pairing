from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DailyCount:
    """Number of fires inside the project area on one day."""

    day: date
    count: int
