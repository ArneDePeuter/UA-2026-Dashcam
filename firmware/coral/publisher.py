import json
import time

import paho.mqtt.client as mqtt


class CrashPublisher:
    def __init__(
        self,
        host: str,
        port: int = 1883,
        topic: str = "events/crash",
        source_id: str = "coral-ml",
        cooldown_s: float = 30.0,
    ):
        self.topic = topic
        self.source_id = source_id
        self.cooldown_s = cooldown_s
        self._last_sent = 0.0

        self._client = mqtt.Client()
        self._client.connect(host, port, keepalive=60)
        self._client.loop_start()

    def publish_crash(self, reason: str) -> bool:
        now = time.time()
        if now - self._last_sent < self.cooldown_s:
            return False
        ts = int(now * 1000)
        payload = {
            "crash_id": f"{self.source_id}-{ts}",
            "timestamp": ts,
            "reason": reason,
        }
        self._client.publish(self.topic, json.dumps(payload), qos=1)
        self._last_sent = now
        return True

    def disconnect(self):
        self._client.loop_stop()
        self._client.disconnect()
