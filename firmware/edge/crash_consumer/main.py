import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any

import aiohttp
from aiomqtt import Client, MqttError


@dataclass
class Config:
    upload_endpoint: str
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    crash_topic: str = "events/crash"
    api_key_topic: str = "config/api_key"
    x_api_key: str | None = None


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
            await client.subscribe(self.config.crash_topic, qos=2)
            await client.subscribe(self.config.api_key_topic, qos=1)
            print(f"Subscribed to {self.config.crash_topic} and {self.config.api_key_topic}")

            async for message in client.messages:
                try:
                    payload = json.loads(message.payload.decode("utf-8"))
                except Exception as e:
                    print(f"Invalid JSON on {message.topic}: {e}")
                    continue
                
                topic = str(message.topic)
                if topic == self.config.crash_topic:
                    await self.handle_crash(payload)
                elif topic == self.config.api_key_topic:
                    self.handle_api_key(payload)

    def handle_api_key(self, payload: dict[str, Any]) -> None:
        api_key = payload.get("x-api-key")

        if api_key is None:
            print("Received invalid API key payload:", payload)
            return

        self.config.x_api_key = str(api_key)
        print("Updated API key from config:", self.config.x_api_key)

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
        if self.config.x_api_key is None:
            print("Cannot upload crash metadata without API key")
            return

        print(f"Uploading crash metadata for event {event.crash_id} at {event.timestamp} with reason: {event.reason}")

        async with aiohttp.ClientSession() as session:
            headers = {
                "x-api-key": self.config.x_api_key
            }

            try:
                async with session.post(
                    self.config.upload_endpoint,
                    json={
                        "event_id": event.crash_id,
                        "timestamp_ms": event.timestamp,
                        "reason": event.reason,
                    },
                    headers=headers,
                ) as response:
                    if response.status != 201:
                        print(f"Failed to upload crash metadata: {response.status} {response.reason}")
                    else:
                        print(f"Successfully uploaded crash metadata for event {event.crash_id}")

            except Exception as e:
                print(f"Error uploading crash metadata: {e}")


async def main() -> None:
    config = Config(
        upload_endpoint=os.getenv("UPLOAD_ENDPOINT"),
        mqtt_host=os.getenv("MQTT_HOST", "localhost"),
        mqtt_port=int(os.getenv("MQTT_PORT", 1883)),
        crash_topic=os.getenv("CRASH_TOPIC", "events/crash"),
        api_key_topic=os.getenv("API_KEY_TOPIC", "config/api_key"),
        x_api_key=os.getenv("X_API_KEY", None),
    )

    service = CrashConsumerService(config)
    await service.run()


if __name__ == "__main__":
    asyncio.run(main())