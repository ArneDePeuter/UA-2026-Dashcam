import threading
import gi
gi.require_version("Gst", "1.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gst, GLib


class VideoDetector:
    def __init__(self):
        self.frame_count = 0
        self.lock = threading.Lock()

    def on_frame(self, sample):
        with self.lock:
            self.frame_count += 1
            if self.frame_count % 30 == 0:
                print(f"[detector] received {self.frame_count} frames", flush=True)

        return Gst.FlowReturn.OK
