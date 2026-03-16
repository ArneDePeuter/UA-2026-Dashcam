from pathlib import Path
import threading
import gi
gi.require_version("Gst", "1.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gst, GLib

from .capturer import VideoCapturer
from .detector import VideoDetector

class VideoPipeline:
    def __init__(
        self,
        capturer: VideoCapturer,
        detector: VideoDetector,
        device="/dev/video0",
        width=640,
        height=480,
        fps=30,
        bitrate_kbps=1000,
        chunk_seconds=1,
    ):
        self.device = device
        self.rolling_dir = Path(capturer.rolling_dir)
        self.rolling_dir.mkdir(parents=True, exist_ok=True)

        self.width = width
        self.height = height
        self.fps = fps
        self.bitrate_kbps = bitrate_kbps
        self.chunk_seconds = chunk_seconds

        self.capturer = capturer
        self.detector = detector

        self.pipeline = None
        self.loop = None
        self.bus = None
        self.splitmux = None
        self.detector_sink = None

        self.current_fragment = None
        self.lock = threading.Lock()

    def build(self):
        max_size_time_ns = int(self.chunk_seconds * 1_000_000_000)

        pipeline_desc = f"""
            v4l2src device={self.device} !
            video/x-raw,format=YUY2,width={self.width},height={self.height},framerate={self.fps}/1 !
            tee name=t

            t. ! queue !
                videoconvert !
                video/x-raw,format=I420 !
                x264enc tune=zerolatency speed-preset=ultrafast key-int-max={self.fps} bitrate={self.bitrate_kbps} !
                h264parse !
                splitmuxsink name=record_sink
                    max-size-time={max_size_time_ns}
                    muxer-factory=matroskamux

            t. ! queue !
                videoconvert !
                videoscale !
                videorate !
                video/x-raw,width=320,height=240,framerate=5/1 !
                videoconvert !
                video/x-raw,format=GRAY8 !
                appsink name=detector_sink emit-signals=true max-buffers=1 drop=true sync=false
        """

        self.pipeline = Gst.parse_launch(pipeline_desc)

        self.splitmux = self.pipeline.get_by_name("record_sink")
        if self.splitmux is None:
            raise RuntimeError("Could not get record_sink")

        self.detector_sink = self.pipeline.get_by_name("detector_sink")
        if self.detector_sink is None:
            raise RuntimeError("Could not get detector_sink")

        self.splitmux.connect("format-location", self._on_format_location)
        self.detector_sink.connect("new-sample", self._on_detector_sample)

        self.bus = self.pipeline.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect("message", self._on_bus_message)

    def _on_format_location(self, splitmux, fragment_id):
        new_path = self.rolling_dir / f"chunk-{fragment_id:06d}.mkv"

        with self.lock:
            previous_fragment = self.current_fragment
            self.current_fragment = new_path

        GLib.idle_add(
            self._handle_fragment_transition,
            str(previous_fragment) if previous_fragment else "",
            priority=GLib.PRIORITY_DEFAULT,
        )

        return str(new_path)

    def _handle_fragment_transition(self, previous_fragment_str):
        previous = Path(previous_fragment_str) if previous_fragment_str else None
        if previous is not None and self.capturer is not None:
            self.capturer.on_chunk_finalized(previous)
        return False

    def _on_detector_sample(self, sink):
        sample = sink.emit("pull-sample")
        if sample is None:
            return Gst.FlowReturn.ERROR

        if self.detector is not None:
            return self.detector.on_frame(sample)

        return Gst.FlowReturn.OK

    def _on_bus_message(self, bus, message):
        msg_type = message.type

        if msg_type == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"[error] {err}", flush=True)
            if debug:
                print(f"[debug] {debug}", flush=True)
            self.stop()

        elif msg_type == Gst.MessageType.EOS:
            print("[eos] end of stream", flush=True)
            self.stop()

        elif msg_type == Gst.MessageType.WARNING:
            err, debug = message.parse_warning()
            print(f"[warning] {err}", flush=True)
            if debug:
                print(f"[debug] {debug}", flush=True)

    def start(self):
        Gst.init(None)
        self.build()

        self.loop = GLib.MainLoop()
        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("Failed to start pipeline")

        print("[pipeline] started", flush=True)
        self.loop.run()

    def stop(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.NULL)

        if self.loop is not None and self.loop.is_running():
            self.loop.quit()

        print("[pipeline] stopped", flush=True)
