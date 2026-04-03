import asyncio
import json
import time
from dataclasses import dataclass
from typing import Optional

from aiomqtt import Client, MqttError


@dataclass
class CrashEvent:
    crash_id: str
    timestamp: int
    reason: str


class Publisher:
    def __init__(
        self,
        mqtt_host: str,
        mqtt_port: int,
        crash_topic: str = "events/crash",
        source_id: str = "coral-ml",
        reconnect_delay_s: float = 2.0,
        queue_size: int = 100,
        cooldown_ms: int = 3000,
    ):
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.crash_topic = crash_topic
        self.source_id = source_id
        self.reconnect_delay_s = reconnect_delay_s
        self.cooldown_ms = cooldown_ms

        self._queue: asyncio.Queue[CrashEvent] = asyncio.Queue(maxsize=queue_size)
        self._task: Optional[asyncio.Task] = None
        self._stopped = False
        self._last_queued_crash_ts: Optional[int] = None

    async def start(self) -> None:
        if self._task is not None:
            return
        self._stopped = False
        self._task = asyncio.create_task(self._run_forever())

    async def stop(self) -> None:
        self._stopped = True
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None

    def publish_crash(
        self,
        reason: str,
        timestamp: Optional[int] = None,
    ) -> bool:
        if timestamp is None:
            timestamp = int(time.time() * 1000)

        timestamp = int(timestamp)

        if not self._can_queue_crash(timestamp):
            return False

        event = CrashEvent(
            crash_id=f"{self.source_id}-{timestamp}",
            timestamp=timestamp,
            reason=str(reason),
        )

        try:
            self._queue.put_nowait(event)
            self._last_queued_crash_ts = timestamp
            return True
        except asyncio.QueueFull:
            return False

    def _can_queue_crash(self, timestamp: int) -> bool:
        if self._last_queued_crash_ts is None:
            return True

        return (timestamp - self._last_queued_crash_ts) >= self.cooldown_ms

    async def _run_forever(self) -> None:
        while not self._stopped:
            try:
                async with Client(self.mqtt_host, self.mqtt_port) as client:

                    while not self._stopped:
                        event = await self._queue.get()

                        payload = {
                            "crash_id": event.crash_id,
                            "timestamp": event.timestamp,
                            "reason": event.reason,
                        }

                        await client.publish(
                            self.crash_topic,
                            json.dumps(payload).encode("utf-8"),
                            qos=1,
                        )

            except asyncio.CancelledError:
                raise
            except MqttError as exc:
                print(f"MQTT error: {exc}")
                await asyncio.sleep(self.reconnect_delay_s)
            except Exception as exc:
                print(f"Unexpected publisher error: {exc}")
                await asyncio.sleep(self.reconnect_delay_s)
