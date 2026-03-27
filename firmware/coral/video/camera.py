import time
from typing import Optional
import cv2
from datetime import timedelta, datetime, timezone

from core.worker import ThreadWorker
from core.timedcollection import TimedCollection
from .frame import Frame


class Camera(ThreadWorker):
    def __init__(
        self,
        *,
        window: timedelta,
        device_index: int = 0,
        fps: float = 30.0,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> None:
        super().__init__(name="camera-capture")

        self._device_index = device_index
        self._target_fps = fps
        self._frame_interval = 1.0 / fps
        self._width = width
        self._height = height

        self._capture: Optional[cv2.VideoCapture] = None

        self.collection: TimedCollection[Frame] = TimedCollection(window=window)

    def run(self) -> None:
        self._open_camera()

        try:
            next_deadline = time.monotonic()

            while not self.stopping:
                frame = self._read_frame()
                if frame is not None:
                    self.collection.insert(frame.capture_time, frame)

                next_deadline += self._frame_interval
                sleep_for = next_deadline - time.monotonic()
                if sleep_for > 0:
                    time.sleep(sleep_for)
                else:
                    next_deadline = time.monotonic()
        finally:
            self._close_camera()

    def _open_camera(self) -> None:
        capture = cv2.VideoCapture(self._device_index)
        if not capture.isOpened():
            raise RuntimeError(f"Could not open camera {self._device_index}")

        if self._width is not None:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        if self._height is not None:
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)

        capture.set(cv2.CAP_PROP_FPS, self._target_fps)
        self._capture = capture

    def _close_camera(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def _read_frame(self) -> Optional[Frame]:
        if self._capture is None:
            return None

        ok, image = self._capture.read()
        if not ok:
            return None

        frame = Frame(
            image=image,
            capture_time=datetime.now(timezone.utc),
        )
        return frame
