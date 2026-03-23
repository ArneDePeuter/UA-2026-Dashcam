from __future__ import annotations

import time
from collections import deque
from queue import Queue, Full
from threading import Lock
from typing import Optional, Deque, List
import cv2

from ..core.worker import ThreadWorker
from .frame import Frame


class Camera(ThreadWorker):
    def __init__(
        self,
        *,
        frame_queue: Queue,
        device_index: int = 0,
        fps: float = 30.0,
        buffer_seconds: float = 10.0,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> None:
        super().__init__(name="camera-capture")

        self._frame_queue = frame_queue
        self._device_index = device_index
        self._target_fps = fps
        self._frame_interval = 1.0 / fps
        self._width = width
        self._height = height

        self._capture: Optional[cv2.VideoCapture] = None
        self._sequence_number = 0

        self._buffer: Deque[Frame] = deque(
            maxlen=max(1, int(buffer_seconds * fps))
        )
        self._buffer_lock = Lock()

    def get_buffer_snapshot(self) -> List[Frame]:
        with self._buffer_lock:
            return list(self._buffer)

    def run(self) -> None:
        self._open_camera()

        try:
            next_deadline = time.monotonic()

            while not self.stopping:
                frame = self._read_frame()
                if frame is not None:
                    with self._buffer_lock:
                        self._buffer.append(frame)

                    try:
                        self._frame_queue.put_nowait(frame)
                    except Full:
                        pass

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
            capture_time=time.monotonic(),
            sequence_number=self._sequence_number,
        )
        self._sequence_number += 1
        return frame
