import asyncio
import json
import os
from dataclasses import dataclass

import aiohttp
from aiomqtt import Client, MqttError


@dataclass
class Config:
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    crash_topic: str = "events/crash"


@dataclass
class CrashEvent:
    crash_id: str
    timestamp: int
    reason: str


class CrashConsumerService:
    def __init__(self, config: Config):
        self.config = config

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
            await client.subscribe(self.config.crash_topic)
            print(f"Subscribed to {self.config.crash_topic}")

            async for message in client.messages:
                try:
                    payload = json.loads(message.payload.decode("utf-8"))
                except Exception as e:
                    print(f"Invalid JSON on {message.topic}: {e}")
                    continue

                await self.handle_crash(payload)

    async def handle_crash(self, payload: dict) -> None:
        crash_id = payload.get("crash_id")
        timestamp = payload.get("timestamp")
        reason = payload.get("reason")

        if crash_id is None or timestamp is None or reason is None:
            print("Ignoring invalid crash event:", payload)
            return

        event = CrashEvent(
            crash_id=str(crash_id),
            timestamp=int(timestamp),
            reason=str(reason),
        )

        await self.upload_crash_metadata(event)

    async def upload_crash_metadata(
        self,
        event: CrashEvent,
    ) -> None:
        print(f"Uploading crash metadata for event {event.crash_id} at {event.timestamp} with reason: {event.reason}")


async def main() -> None:
    config = Config(
        mqtt_host=os.getenv("MQTT_HOST", "localhost"),
        mqtt_port=int(os.getenv("MQTT_PORT", 1883)),
        crash_topic=os.getenv("CRASH_TOPIC", "events/crash")
    )

    service = CrashConsumerService(config)
    await service.run()


if __name__ == "__main__":
    asyncio.run(main())