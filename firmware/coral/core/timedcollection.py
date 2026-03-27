from collections import deque
from datetime import datetime, timedelta
from itertools import islice
from typing import Deque, Generic, TypeVar, Tuple, List
from threading import Lock

T = TypeVar("T")


class TimedCollection(Generic[T]):
    def __init__(self, window: timedelta):
        self.window = window
        self.data: Deque[Tuple[datetime, T]] = deque()
        self.lock = Lock()

    def insert(self, ts: datetime, value: T) -> None:
        with self.lock:
            self.data.append((ts, value))
            self._discard_locked(ts)

    def discard(self, now: datetime) -> None:
        with self.lock:
            self._discard_locked(now)

    def _discard_locked(self, now: datetime) -> None:
        cutoff = now - self.window
        while self.data and self.data[0][0] < cutoff:
            self.data.popleft()

    def most_recent(self, k: int) -> List[T]:
        if k <= 0:
            return []
        with self.lock:
            n = len(self.data)
            return [v for _, v in islice(self.data, max(0, n - k), n)]

    def between(self, start: datetime, end: datetime) -> List[T]:
        with self.lock:
            return [v for ts, v in self.data if start <= ts <= end]
