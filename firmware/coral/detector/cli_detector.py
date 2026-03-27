from core.events import CrashEvent
from core.worker import ThreadWorker
from core.pubsub import EventBus


class CliDetector(ThreadWorker):
    def __init__(
        self,
        *,
        event_bus: EventBus,
    ) -> None:
        super().__init__(name="cli-detector")
        self._event_bus = event_bus

    def run(self) -> None:
        while not self.stopping:
            input()
            self._event_bus.publish(CrashEvent(reason="detected crash manually"))
