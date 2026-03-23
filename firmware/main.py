import asyncio
from queue import Queue

from dashcam import video
from dashcam.core.pubsub import EventBus
from dashcam.core.events import CrashEvent


async def main() -> None:
    frame_queue: Queue[video.Frame] = Queue(maxsize=32)

    event_bus = EventBus(asyncio.get_running_loop())

    camera = video.Camera(
        frame_queue=frame_queue,
        device_index=0,
        fps=30.0,
        buffer_seconds=10.0,
        width=None,
        height=None,
    )

    crash_detector = video.SimpleCrashDetector(
        frame_queue=frame_queue,
        event_bus=event_bus,
        cooldown_seconds=5.0,
    )

    clip_recorder = video.ClipRecorder(
        camera=camera,
        post_event_seconds=5.0,
    )
    event_bus.subscribe_sync(CrashEvent, clip_recorder)

    camera.start()
    crash_detector.start()

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        crash_detector.stop()
        camera.stop()
        await event_bus.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
