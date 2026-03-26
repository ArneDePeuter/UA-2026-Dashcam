import asyncio
from queue import Queue

import video
from core.pubsub import EventBus
from core.events import CrashEvent
from sensor import gps, accelerometer

async def main() -> None:
    frame_queue: Queue[video.Frame] = Queue(maxsize=32)

    event_bus = EventBus(asyncio.get_running_loop())

    # camera = video.Camera(
    #     frame_queue=frame_queue,
    #     device_index=0,
    #     fps=30.0,
    #     buffer_seconds=10.0,
    #     width=None,
    #     height=None,
    # )
    # clip_recorder = video.ClipRecorder(
    #     camera=camera,
    #     post_event_seconds=5.0,
    # )
    # event_bus.subscribe_sync(CrashEvent, clip_recorder)

    gps_server = gps.GpsServer(port=9001)
    accelerometer_server = accelerometer.AccelerometerServer(port=9000)

    # camera.start()
    gps_server.start()
    accelerometer_server.start()

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # camera.stop()
        gps_server.stop()
        accelerometer_server.stop()
        await event_bus.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
