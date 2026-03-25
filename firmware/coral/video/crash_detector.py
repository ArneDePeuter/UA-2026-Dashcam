from abc import ABC, abstractmethod
from queue import Queue, Empty

from ..core.events import CrashEvent
from ..core.worker import ThreadWorker
from ..core.pubsub import EventBus
from .frame import Frame


class CrashDetector(ThreadWorker, ABC):
    def __init__(
        self,
        *,
        frame_queue: Queue,
        event_bus: EventBus,
        cooldown_seconds: float = 5.0,
    ) -> None:
        super().__init__(name="crash-detector")

        self._frame_queue = frame_queue
        self._event_bus = event_bus
        self._cooldown_seconds = cooldown_seconds
        self._last_crash_capture_time = float("-inf")

    def run(self) -> None:
        while not self.stopping:
            try:
                frame: Frame = self._frame_queue.get(timeout=0.2)
            except Empty:
                continue

            if not self.is_crash(frame):
                continue

            if frame.capture_time - self._last_crash_capture_time < self._cooldown_seconds:
                continue

            self._last_crash_capture_time = frame.capture_time
            self._event_bus.publish(CrashEvent(reason="detected crash in video"))

    @abstractmethod
    def is_crash(self, frame: Frame) -> bool: ...
