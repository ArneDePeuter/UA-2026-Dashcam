from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Event:
    pass


@dataclass
class CrashEvent(Event):
    reason: str
    capture_time: Optional[datetime] = None
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.capture_time is None:
            self.capture_time = datetime.now(tz=timezone.utc)

        if self.id is None:
            self.id = f"{int(self.capture_time.timestamp() * 1000)}"