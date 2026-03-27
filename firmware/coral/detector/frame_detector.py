from abc import ABC, abstractmethod
import time

from core.events import CrashEvent
from core.worker import ThreadWorker
from core.pubsub import EventBus
from core.timedcollection import TimedCollection
from video.frame import Frame


class FrameDetector(ThreadWorker, ABC):
    def __init__(
        self,
        *,
        frame_collection: TimedCollection[Frame],
        event_bus: EventBus,
        cooldown_seconds: float = 5.0,
    ) -> None:
        super().__init__(name="frame-detector")

        self._frame_collection = frame_collection
        self._event_bus = event_bus
        self._cooldown_seconds = cooldown_seconds

    def run(self) -> None:
        while not self.stopping:
            start_time = time.monotonic()

            frames = self._frame_collection.most_recent(1)
            if not frames:
                continue
            frame = frames[0]
            
            if self.is_crash(frame):
                self._event_bus.publish(CrashEvent(reason="detected crash in video"))

            stop_time = time.monotonic()

            elapsed = stop_time - start_time
            sleep_for = self._cooldown_seconds - elapsed
            if sleep_for > 0:
                time.sleep(sleep_for)

    @abstractmethod
    def is_crash(self, frame: Frame) -> bool: ...
