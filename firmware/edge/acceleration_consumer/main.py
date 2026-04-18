import asyncio
import json
import math
import os
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import aiohttp
from aiomqtt import Client, MqttError


@dataclass
class Config:
    upload_endpoint: str

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883

    acceleration_topic: str = "sample/acceleration"
    crash_topic: str = "events/crash"
    api_key_topic: str = "config/api_key"

    pre_window_ms: int = 3000
    post_window_ms: int = 2000
    retention_margin_ms: int = 5000

    crash_threshold_g: float = 2.5
    crash_cooldown_ms: int = 3000
    crash_source_id: str = "acceleration-consumer"

    reconnect_delay_s: float = 2.0

    x_api_key: str | None = None

@dataclass
class CrashEvent:
    crash_id: str
    timestamp: int
    reason: str


@dataclass
class AccelerationBuffer:
    retention_ms: int
    samples: deque[dict[str, Any]] = field(default_factory=deque)

    def append(self, sample: dict[str, Any]) -> None:
        ts = sample["timestamp"]
        self.samples.append(sample)
        self.prune(ts)

    def prune(self, now_ts: int | None = None) -> None:
        if not self.samples:
            return

        if now_ts is None:
            now_ts = self.samples[-1]["timestamp"]

        cutoff = now_ts - self.retention_ms
        while self.samples and self.samples[0]["timestamp"] < cutoff:
            self.samples.popleft()

    def window(self, center_ts: int, pre_ms: int, post_ms: int) -> list[dict[str, Any]]:
        start_ts = center_ts - pre_ms
        end_ts = center_ts + post_ms

        return [
            sample
            for sample in self.samples
            if start_ts <= sample["timestamp"] <= end_ts
        ]


class AccelerationCrashBufferService:
    def __init__(self, config: Config):
        self.config = config
        retention_ms = (
            config.pre_window_ms
            + config.post_window_ms
            + config.retention_margin_ms
        )

        self.buffer = AccelerationBuffer(retention_ms=retention_ms)
        self.buffer_lock = asyncio.Lock()

        self.last_published_crash_ts: int | None = None

    async def run(self) -> None:
        while True:
            try:
                await self._mqtt_loop()
            except MqttError as e:
                print("MQTT error:", e)
                await asyncio.sleep(self.config.reconnect_delay_s)
            except Exception as e:
                print("Unexpected service error:", e)
                await asyncio.sleep(self.config.reconnect_delay_s)

    async def _mqtt_loop(self) -> None:
        print(f"Connecting to MQTT broker {self.config.mqtt_host}:{self.config.mqtt_port}")

        async with Client(self.config.mqtt_host, self.config.mqtt_port) as client:
            await client.subscribe(self.config.acceleration_topic)
            await client.subscribe(self.config.crash_topic, qos=2)
            await client.subscribe(self.config.api_key_topic, qos=1)
            print(f"Subscribed to {self.config.acceleration_topic}, {self.config.crash_topic}, and {self.config.api_key_topic}")

            async for message in client.messages:
                try:
                    payload = json.loads(message.payload.decode("utf-8"))
                except Exception as e:
                    print(f"Invalid JSON on {message.topic}: {e}")
                    continue

                topic = str(message.topic)

                if topic == self.config.acceleration_topic:
                    await self.handle_acceleration(client, payload)
                elif topic == self.config.crash_topic:
                    await self.handle_crash(payload)
                elif topic == self.config.api_key_topic:
                    self.handle_api_key(payload)

    def handle_api_key(self, payload: dict[str, Any]) -> None:
        api_key = payload.get("x-api-key")

        if api_key is None:
            print("Ignoring invalid API key message:", payload)
            return

        self.config.x_api_key = str(api_key)
        print("Updated API key from config topic")

    @staticmethod
    def magnitude_g(ax: float, ay: float, az: float) -> float:
        return math.sqrt(ax * ax + ay * ay + az * az)

    def should_publish_local_crash(self, ts: int) -> bool:
        if self.last_published_crash_ts is None:
            self.last_published_crash_ts = ts
            return True

        if ts - self.last_published_crash_ts >= self.config.crash_cooldown_ms:
            self.last_published_crash_ts = ts
            return True

        return False

    async def publish_crash_event(
        self,
        client: Client,
        timestamp: int,
    ) -> None:
        crash_id = f"{self.config.crash_source_id}-{timestamp}"

        event = {
            "crash_id": crash_id,
            "timestamp": timestamp,
            "reason": "acceleration threshold exceeded",
        }

        await client.publish(self.config.crash_topic, json.dumps(event).encode("utf-8"), qos=1)

    async def handle_acceleration(self, client: Client, payload: dict[str, Any]) -> None:
        ts = payload.get("timestamp")
        ax = payload.get("ax")
        ay = payload.get("ay")
        az = payload.get("az")

        if ts is None or ax is None or ay is None or az is None:
            print("Ignoring invalid acceleration sample:", payload)
            return

        ts = int(ts)
        ax = float(ax)
        ay = float(ay)
        az = float(az)

        normalized_sample = {
            "timestamp": ts,
            "ax": ax,
            "ay": ay,
            "az": az,
        }

        async with self.buffer_lock:
            self.buffer.append(normalized_sample)

        magnitude = self.magnitude_g(ax, ay, az)

        if magnitude >= self.config.crash_threshold_g and self.should_publish_local_crash(ts):
            await self.publish_crash_event(
                client=client,
                timestamp=ts
            )

    async def handle_crash(self, payload: dict[str, Any]) -> None:
        crash_id = payload.get("crash_id")
        ts = payload.get("timestamp")
        reason = payload.get("reason")

        if crash_id is None or ts is None:
            print("Ignoring invalid crash event:", payload)
            return

        event = CrashEvent(
            crash_id=str(crash_id),
            timestamp=int(ts),
            reason=reason,
        )

        asyncio.create_task(self.process_crash_event(event))

    async def process_crash_event(self, event: CrashEvent) -> None:
        now_ms = int(time.time() * 1000)
        ready_at_ms = event.timestamp + self.config.post_window_ms
        wait_ms = max(0, ready_at_ms - now_ms)

        if wait_ms > 0:
            await asyncio.sleep(wait_ms / 1000.0)

        async with self.buffer_lock:
            samples = self.buffer.window(
                center_ts=event.timestamp,
                pre_ms=self.config.pre_window_ms,
                post_ms=self.config.post_window_ms,
            )

        await self.send_samples(
            crash_id=event.crash_id,
            samples=samples
        )

    async def send_samples(
        self,
        crash_id: str,
        samples: list[dict[str, Any]],
    ) -> None:
        if self.config.x_api_key is None:
            print("Cannot upload crash samples without API key")
            return
        
        print(f"Uploading {len(samples)} samples for crash event {crash_id}")

        async with aiohttp.ClientSession() as session:
            headers = {
                "x-api-key": self.config.x_api_key
            }

            try:
                # for each sample replace timestamp with timestamp_ms

                samples = [
                    {
                        "timestamp_ms": sample["timestamp"],
                        "ax": sample["ax"],
                        "ay": sample["ay"],
                        "az": sample["az"],
                    }
                    for sample in samples
                ]

                async with session.post(
                    self.config.upload_endpoint,
                    json={
                        "event_id": crash_id,
                        "data": samples,
                    },
                    headers=headers,
                ) as response:
                    if response.status != 201:
                        print(f"Failed to upload crash samples: {response.status} {response.reason}")
                    else:
                        print(f"Successfully uploaded crash samples for event {crash_id}")

            except Exception as e:
                print(f"Error uploading crash samples for event {crash_id}: {e}")


async def main() -> None:
    config = Config(
        upload_endpoint = os.getenv("UPLOAD_ENDPOINT"),
        mqtt_host=os.getenv("MQTT_HOST", "localhost"),
        mqtt_port=int(os.getenv("MQTT_PORT", 1883)),
        acceleration_topic=os.getenv("ACCELERATION_TOPIC", "sample/acceleration"),
        crash_topic=os.getenv("CRASH_TOPIC", "events/crash"),
        api_key_topic=os.getenv("API_KEY_TOPIC", "config/api_key"),
        pre_window_ms=int(os.getenv("PRE_WINDOW_MS", 5000)),
        post_window_ms=int(os.getenv("POST_WINDOW_MS", 5000)),
        retention_margin_ms=int(os.getenv("RETENTION_MARGIN_MS", 5000)),
        crash_threshold_g=float(os.getenv("CRASH_THRESHOLD_G", 2.5)),
        crash_cooldown_ms=int(os.getenv("CRASH_COOLDOWN_MS", 3000)),
        crash_source_id=os.getenv("CRASH_SOURCE_ID", "acceleration-consumer"),
        x_api_key=os.getenv("X_API_KEY", None),
    )

    service = AccelerationCrashBufferService(config)
    await service.run()


if __name__ == "__main__":
    asyncio.run(main())
