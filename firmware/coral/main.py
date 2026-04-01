import asyncio
import time as pytime

from publisher import Publisher


def time() -> int:
    return int(pytime.time() * 1000)


def machine_learning(publisher: Publisher):
    # Placeholder for ML model inference logic.
    # In a real implementation, this would analyze video frames and call publisher.publish_crash(reason) when a crash is detected.
    reason = "Simulated crash detected by ML model."
    timestamp = time()
    publisher.publish_crash(reason, timestamp)


async def main() -> None:
    publisher = Publisher(
        mqtt_host="192.168.174.72",
        mqtt_port=1883,
        crash_topic="events/crash",
        source_id="coral-dev-board",
        cooldown_ms=1000,
    )

    await publisher.start()

    try:
        machine_learning(publisher)
    except Exception as e:
        print(f"Error occurred: {e}")

    await asyncio.sleep(1.0)
    await publisher.stop()


if __name__ == "__main__":
    asyncio.run(main())
