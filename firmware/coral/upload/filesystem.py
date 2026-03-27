from datetime import timedelta, datetime, timezone
import os
import time
import cv2
import json
import logging

from core.events import CrashEvent
from core.pubsub import SyncSubscriber
from core.timedcollection import TimedCollection

from video.frame import Frame
from sensor.gps import GpsSample
from sensor.accelerometer import AccelerationSample


logger = logging.getLogger(__name__)


class FilesystemStorer(SyncSubscriber[CrashEvent]):
    def __init__(
        self,
        pre_capture_timedelta: timedelta,
        post_capture_timedelta: timedelta,
        extra_wait_timedelta: timedelta,
        storage_directory: str,
        camera_fps: float,        
        frame_collection: TimedCollection[Frame],
        gps_collection: TimedCollection[GpsSample],
        accelerometer_collection: TimedCollection[AccelerationSample],
    ) -> None:
        self.pre_capture_timedelta = pre_capture_timedelta
        self.post_capture_timedelta = post_capture_timedelta
        self.extra_wait_timedelta = extra_wait_timedelta

        self.storage_directory = storage_directory
        
        self.camera_fps = camera_fps

        self.frame_collection = frame_collection
        self.gps_collection = gps_collection
        self.accelerometer_collection = accelerometer_collection

    def handle(self, event: CrashEvent) -> None:
        logger.info(f"Received CrashEvent with reason: {event.reason}. Storing data to filesystem...")

        start = event.capture_time - self.pre_capture_timedelta
        end = event.capture_time + self.post_capture_timedelta

        now = datetime.now(tz=timezone.utc)

        # sleep until ready to read data, to ensure all relevant data has been captured
        if end > now:
            time_to_wait = (end - now + self.extra_wait_timedelta).total_seconds()
            logger.info(f"Waiting for {time_to_wait:.2f} seconds to ensure all relevant data is captured...")
            time.sleep(time_to_wait)
        
        frames = self.frame_collection.between(start, end)
        gps_samples = self.gps_collection.between(start, end)
        accel_samples = self.accelerometer_collection.between(start, end)

        event_dir = f"{self.storage_directory}/{event.id}"
        os.makedirs(event_dir, exist_ok=True)

        video_path = f"{event_dir}/video.mp4"
        if frames:
            logger.info(f"Saving {len(frames)} frames to {video_path}...")
            height, width, _ = frames[0].image.shape
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out = cv2.VideoWriter(video_path, fourcc, self.camera_fps, (width, height))

            for frame in frames:
                out.write(frame.image)

            out.release()
            logger.info(f"Video saved to {video_path}")
        
        gps_path = f"{event_dir}/gps.json"
        logger.info(f"Saving {len(gps_samples)} GPS samples to {gps_path}...")
        with open(gps_path, "w") as f:
            json.dump([s.__dict__ for s in gps_samples], f, default=str)
        logger.info(f"GPS data saved to {gps_path}")
        
        accel_path = f"{event_dir}/accelerometer.json"
        logger.info(f"Saving {len(accel_samples)} accelerometer samples to {accel_path}...")
        with open(accel_path, "w") as f:
            json.dump([s.__dict__ for s in accel_samples], f, default=str)
        logger.info(f"Accelerometer data saved to {accel_path}")

        logger.info(f"Saving metadata to {event_dir}/metadata.json...")
        with open(f"{event_dir}/metadata.json", "w") as f:
            json.dump({
                "id": event.id,
                "reason": event.reason,
                "capture_time": event.capture_time.isoformat(),
            }, f, default=str)
        logger.info(f"Metadata saved to {event_dir}/metadata.json")
