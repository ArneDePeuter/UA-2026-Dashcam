from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Event:
    pass


@dataclass
class CrashEvent(Event):
    reason: str
    timestamp: Optional[datetime] = None
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.now(tz=timezone.utc)

        if self.id is None:
            self.id = f"{int(self.timestamp.timestamp() * 1000)}"