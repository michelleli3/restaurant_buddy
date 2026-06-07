from dataclasses import dataclass, field
from datetime import time
from typing import Optional


@dataclass
class Target:
    name: str
    platform: str
    venue_id: str
    party_size: int
    dates: list[str]
    earliest_time: time
    latest_time: time
    seat_type: Optional[str] = None

    failures: int = field(default=0, repr=False)
    booked: bool = field(default=False, repr=False)


@dataclass
class Slot:
    date: str
    time: time
    token: str          # platform-specific booking token
    seat_type: str = ""
