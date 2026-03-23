import time
from threading import Lock
import cv2

from ..core.events import CrashEvent
from ..core.pubsub import SyncSubscriber
from .camera import Camera


class ClipRecorder(SyncSubscriber[CrashEvent]):
    def __init__(
        self,
        *,
        camera: Camera,
        post_event_seconds: float = 5.0,
        poll_interval_seconds: float = 0.02,
    ) -> None:
        self._camera = camera
        self._post_event_seconds = post_event_seconds
        self._poll_interval_seconds = poll_interval_seconds
        self._lock = Lock()

    def handle(self, event: CrashEvent) -> None:
        with self._lock:
            pre_frames = self._camera.get_buffer_snapshot()
            deadline = time.monotonic() + self._post_event_seconds

            post_frames = []
            last_sequence_number = (
                pre_frames[-1].sequence_number if pre_frames else -1
            )

            while time.monotonic() < deadline:
                snapshot = self._camera.get_buffer_snapshot()
                new_frames = [
                    frame
                    for frame in snapshot
                    if frame.sequence_number > last_sequence_number
                ]
                if new_frames:
                    post_frames.extend(new_frames)
                    last_sequence_number = new_frames[-1].sequence_number

                time.sleep(self._poll_interval_seconds)

        # store the clip to disk
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        height, width = pre_frames[0].image.shape[:2]
        out = cv2.VideoWriter(
            f"crash_{event.timestamp}.mp4",
            fourcc,
            self._camera._target_fps,
            (width, height),
        )

        for frame in pre_frames + post_frames:
            out.write(frame.image)
        
        out.release()
