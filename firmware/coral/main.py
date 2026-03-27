import asyncio
from datetime import timedelta
import logging
import signal

from core.events import CrashEvent
from core.pubsub import EventBus
from sensor import gps, accelerometer
from video import camera
from upload import filesystem
from detector import cli_detector


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

async def main() -> None:
    pre_capture_timedelta = timedelta(seconds=5)
    post_capture_timedelta = timedelta(seconds=5)
    extra_wait_timedelta = timedelta(seconds=1)
    capture_window = pre_capture_timedelta + post_capture_timedelta + extra_wait_timedelta

    event_bus = EventBus(asyncio.get_running_loop())

    FPS = 10.0
    camera_ = camera.Camera(
        window=capture_window,
        device_index=0,
        fps=FPS,
        width=640,
        height=480,
    )
    gps_server = gps.GpsServer(window=capture_window, port=9001)
    accelerometer_server = accelerometer.AccelerometerServer(window=capture_window, port=9000)

    cli_detector_ = cli_detector.CliDetector(event_bus=event_bus)

    filesystem_storer = filesystem.FilesystemStorer(
        pre_capture_timedelta=pre_capture_timedelta,
        post_capture_timedelta=post_capture_timedelta,
        extra_wait_timedelta=extra_wait_timedelta,
        storage_directory="./events",
        camera_fps=FPS,
        frame_collection=camera_.collection,
        gps_collection=gps_server.collection,
        accelerometer_collection=accelerometer_server.collection,
    )
    event_bus.subscribe_sync(CrashEvent, filesystem_storer)

    thread_workers = [camera_, gps_server, accelerometer_server, cli_detector_]

    for worker in thread_workers:
        worker.start()

    stop_event = asyncio.Event()

    def shutdown():
        stop_event.set()
        logger.info("Shutdown signal received, stopping workers...")
    
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGINT, shutdown)
    loop.add_signal_handler(signal.SIGTERM, shutdown)

    logger.info("System is running. Press Ctrl+C to stop.")

    await stop_event.wait()

    for worker in thread_workers:
        worker.stop()
    await event_bus.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
