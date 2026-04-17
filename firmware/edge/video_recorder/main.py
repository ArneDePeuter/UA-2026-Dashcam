import asyncio
import json
import os
import shutil
import signal
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path
from threading import Thread, Lock
from typing import Any, Optional

import gi
import aiohttp
from aiomqtt import Client, MqttError

gi.require_version("Gst", "1.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gst, GLib

Gst.init(None)


# ----------------------------
# Models
# ----------------------------

@dataclass
class Config:
    upload_endpoint: str
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883

    crash_topic: str = "events/crash"
    api_key_topic: str = "config/api_key"

    video_device: str = "/dev/video1"
    video_width: int = 1280
    video_height: int = 720
    video_fps: int = 30

    pre_window_ms: int = 5000
    post_window_ms: int = 5000
    retention_margin_ms: int = 5000

    fragment_ms: int = 1000
    recordings_dir: str = "/var/lib/video-recorder/fragments"
    clips_dir: str = "/var/lib/video-recorder/clips"
    manifest_path: str = "/var/lib/video-recorder/manifest.json"

    reconnect_delay_s: float = 2.0
    x_api_key: str | None = None


@dataclass
class CrashEvent:
    crash_id: str
    timestamp: int
    reason: str


@dataclass
class FragmentRecord:
    fragment_id: int
    path: str
    utc_start_ms: int
    utc_end_ms: Optional[int] = None
    closed: bool = False


# ----------------------------
# Manifest / rolling index
# ----------------------------

class FragmentIndex:
    def __init__(self, manifest_path: str, retention_ms: int):
        self.manifest_path = Path(manifest_path)
        self.retention_ms = retention_ms
        self.lock = Lock()
        self.fragments: list[FragmentRecord] = []
        self.current_fragment: FragmentRecord | None = None
        self.next_fragment_id = 0

        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not self.manifest_path.exists():
            return

        try:
            payload = json.loads(self.manifest_path.read_text())
            loaded: list[FragmentRecord] = []

            for raw in payload.get("fragments", []):
                item = dict(raw)
                allowed_keys = {"fragment_id", "path", "utc_start_ms", "utc_end_ms", "closed"}
                item = {k: v for k, v in item.items() if k in allowed_keys}
                loaded.append(FragmentRecord(**item))

            self.fragments = loaded
            if self.fragments:
                self.next_fragment_id = max(x.fragment_id for x in self.fragments) + 1
        except Exception as exc:
            print(f"manifest load failed: {exc}")

    def _save(self) -> None:
        payload = {"fragments": [asdict(f) for f in self.fragments]}
        tmp = self.manifest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2))
        tmp.replace(self.manifest_path)

    def start_fragment(self, path: str) -> FragmentRecord:
        now_ms = int(time.time() * 1000)

        with self.lock:
            if self.current_fragment and not self.current_fragment.closed:
                self.current_fragment.utc_end_ms = now_ms
                self.current_fragment.closed = True

            rec = FragmentRecord(
                fragment_id=self.next_fragment_id,
                path=path,
                utc_start_ms=now_ms,
                utc_end_ms=None,
                closed=False,
            )
            self.next_fragment_id += 1
            self.fragments.append(rec)
            self.current_fragment = rec
            self._save()
            return rec

    def close_current_fragment(self) -> None:
        now_ms = int(time.time() * 1000)

        with self.lock:
            if self.current_fragment and not self.current_fragment.closed:
                self.current_fragment.utc_end_ms = now_ms
                self.current_fragment.closed = True
                self._save()

    def prune(self) -> None:
        cutoff_ms = int(time.time() * 1000) - self.retention_ms

        with self.lock:
            keep: list[FragmentRecord] = []

            for frag in self.fragments:
                frag_end = frag.utc_end_ms if frag.utc_end_ms is not None else int(time.time() * 1000)
                if frag_end >= cutoff_ms:
                    keep.append(frag)
                else:
                    try:
                        os.remove(frag.path)
                    except FileNotFoundError:
                        pass
                    except Exception as exc:
                        print(f"failed to delete old fragment {frag.path}: {exc}")

            self.fragments = keep
            self._save()

    def query(self, start_ms: int, end_ms: int) -> list[FragmentRecord]:
        with self.lock:
            out: list[FragmentRecord] = []
            now_ms = int(time.time() * 1000)

            for frag in self.fragments:
                frag_end = frag.utc_end_ms if frag.utc_end_ms is not None else now_ms
                if not (frag_end < start_ms or frag.utc_start_ms > end_ms):
                    out.append(frag)

            return out


# ----------------------------
# GStreamer recorder
# ----------------------------

class GstRecorder:
    def __init__(self, config: Config, index: FragmentIndex):
        self.config = config
        self.index = index

        self.pipeline: Gst.Pipeline | None = None
        self.mainloop: GLib.MainLoop | None = None
        self.thread: Thread | None = None

        Path(self.config.recordings_dir).mkdir(parents=True, exist_ok=True)
        Path(self.config.clips_dir).mkdir(parents=True, exist_ok=True)

        self._build()

    def _build(self) -> None:
        pipeline_str = f"""
            v4l2src device={self.config.video_device} !
            image/jpeg,width={self.config.video_width},height={self.config.video_height},framerate={self.config.video_fps}/1 !
            jpegparse !
            splitmuxsink name=recorder
                muxer-factory=avimux
                location={self.config.recordings_dir}/fragment-%06d.avi
                max-size-time={self.config.fragment_ms * 1_000_000}
                async-finalize=true
        """

        self.pipeline = Gst.parse_launch(pipeline_str)
        assert isinstance(self.pipeline, Gst.Pipeline)

        recorder = self.pipeline.get_by_name("recorder")
        if recorder is None:
            raise RuntimeError("splitmuxsink not found")

        recorder.connect("format-location-full", self._on_format_location_full)

        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self._on_bus_message)

    def _on_format_location_full(
        self,
        splitmux: Gst.Element,
        fragment_id: int,
        first_sample: Gst.Sample,
    ) -> str:
        now_ms = int(time.time() * 1000)
        path = str(Path(self.config.recordings_dir) / f"fragment-{now_ms}-{fragment_id:06d}.mkv")
        rec = self.index.start_fragment(path)
        self.index.prune()
        return path

    def _on_bus_message(self, bus: Gst.Bus, message: Gst.Message) -> None:
        if message.type == Gst.MessageType.ERROR:
            err, dbg = message.parse_error()
            print(f"[GST][ERROR] {err}")
            if dbg:
                print(f"[GST][DEBUG] {dbg}")
        elif message.type == Gst.MessageType.EOS:
            print("[GST] EOS")

    def start(self) -> None:
        def runner() -> None:
            self.mainloop = GLib.MainLoop()
            ret = self.pipeline.set_state(Gst.State.PLAYING)
            if ret == Gst.StateChangeReturn.FAILURE:
                raise RuntimeError("failed to start GStreamer recorder")
            self.mainloop.run()

        self.thread = Thread(target=runner, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.index.close_current_fragment()

        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.NULL)

        if self.mainloop is not None and self.mainloop.is_running():
            self.mainloop.quit()

        if self.thread is not None:
            self.thread.join(timeout=2.0)


# ----------------------------
# Clip builder
# ----------------------------

class ClipBuilder:
    def __init__(self, config: Config, index: FragmentIndex):
        self.config = config
        self.index = index

    async def build_clip_for_event(self, event: CrashEvent) -> Optional[Path]:
        clip_start_ms = event.timestamp - self.config.pre_window_ms
        clip_end_ms = event.timestamp + self.config.post_window_ms
        duration_s = max(0.001, (clip_end_ms - clip_start_ms) / 1000.0)

        fragments = self.index.query(clip_start_ms, clip_end_ms)
        if not fragments:
            print(f"No fragments found for crash {event.crash_id}")
            return None

        fragments = sorted(fragments, key=lambda x: x.utc_start_ms)

        first = fragments[0]
        ss_s = max(0.0, (clip_start_ms - first.utc_start_ms) / 1000.0)

        work_dir = Path(self.config.clips_dir) / event.crash_id
        work_dir.mkdir(parents=True, exist_ok=True)

        concat_txt = work_dir / "inputs.txt"
        out_path = work_dir / f"{event.crash_id}.mp4"

        with concat_txt.open("w") as f:
            for frag in fragments:
                f.write(f"file '{Path(frag.path).resolve()}'\n")

        # Re-encode to a portable MP4 clip.
        # Concat demuxer makes the selected files look like one input. FFmpeg documents
        # that it adjusts timestamps across the listed files.
        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_txt),
            "-ss", f"{ss_s:.3f}",
            "-t", f"{duration_s:.3f}",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-pix_fmt", "yuv420p",
            str(out_path),
        ]

        print("Running:", " ".join(cmd))
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            print("ffmpeg failed")
            print(stderr.decode(errors="ignore"))
            return None

        return out_path


# ----------------------------
# Recorder service
# ----------------------------

class VideoRecorderService:
    def __init__(self, config: Config):
        self.config = config

        retention_ms = (
            config.pre_window_ms
            + config.post_window_ms
            + config.retention_margin_ms
            + config.fragment_ms
        )

        self.index = FragmentIndex(config.manifest_path, retention_ms=retention_ms)
        self.recorder = GstRecorder(config, self.index)
        self.clip_builder = ClipBuilder(config, self.index)

    async def run(self) -> None:
        self.recorder.start()

        while True:
            try:
                await self._mqtt_loop()
            except MqttError as e:
                print("MQTT error:", e)
                await asyncio.sleep(self.config.reconnect_delay_s)
            except Exception as e:
                print("Unexpected service error:", e)
                await asyncio.sleep(self.config.reconnect_delay_s)

    async def _mqtt_loop(self) -> None:
        print(f"Connecting to MQTT broker {self.config.mqtt_host}:{self.config.mqtt_port}")

        async with Client(self.config.mqtt_host, self.config.mqtt_port) as client:
            await client.subscribe(self.config.crash_topic, qos=2)
            await client.subscribe(self.config.api_key_topic, qos=1)
            print(f"Subscribed to {self.config.crash_topic} and {self.config.api_key_topic}")

            async for message in client.messages:
                try:
                    payload = json.loads(message.payload.decode("utf-8"))
                except Exception as e:
                    print(f"Invalid JSON on {message.topic}: {e}")
                    continue

                topic = str(message.topic)

                if topic == self.config.crash_topic:
                    await self.handle_crash(payload)
                elif topic == self.config.api_key_topic:
                    self.handle_api_key(payload)

    def handle_api_key(self, payload: dict[str, Any]) -> None:
        api_key = payload.get("x-api-key")
        if api_key is None:
            print("Ignoring invalid API key message:", payload)
            return

        self.config.x_api_key = str(api_key)
        print("Updated API key from config topic")

    async def handle_crash(self, payload: dict[str, Any]) -> None:
        crash_id = payload.get("crash_id")
        ts = payload.get("timestamp")
        reason = payload.get("reason")

        if crash_id is None or ts is None:
            print("Ignoring invalid crash event:", payload)
            return

        event = CrashEvent(
            crash_id=str(crash_id),
            timestamp=int(ts),
            reason=str(reason) if reason is not None else "unknown",
        )

        asyncio.create_task(self.process_crash_event(event))

    async def process_crash_event(self, event: CrashEvent) -> None:
        now_ms = int(time.time() * 1000)
        ready_at_ms = event.timestamp + self.config.post_window_ms
        wait_ms = max(0, ready_at_ms - now_ms)

        if wait_ms > 0:
            await asyncio.sleep(wait_ms / 1000.0)

        clip_path = await self.clip_builder.build_clip_for_event(event)
        if clip_path is None:
            print(f"Crash {event.crash_id}: no clip built")
            return

        await self.upload_clip(event, clip_path)

    async def upload_clip(self, event: CrashEvent, clip_path: Path) -> None:
        print(f"Crash {event.crash_id}: upload {clip_path}")

        if self.config.x_api_key is None:
            print("Cannot upload clip without API key")
            return
        
        async with aiohttp.ClientSession() as session:
            headers = {
                "x-api-key": self.config.x_api_key
            }

            try:
                form = aiohttp.FormData()
                form.add_field("event_id", str(event.crash_id))

                with clip_path.open("rb") as f:
                    form.add_field(
                        "file",
                        f,
                        filename=clip_path.name,
                        content_type="application/octet-stream",
                    )

                    async with session.post(
                        self.config.upload_endpoint,
                        data=form,
                        headers=headers,
                    ) as response:
                        if response.status != 201:
                            body = await response.text()
                            print(f"Failed to upload clip: {response.status} {response.reason} - {body}")
                            return

                print(f"Clip uploaded successfully for crash {event.crash_id}")

            except Exception as e:
                print(f"Error uploading clip for crash {event.crash_id}: {e}")


    async def shutdown(self) -> None:
        self.recorder.stop()


# ----------------------------
# Main
# ----------------------------

async def main() -> None:
    config = Config(
        upload_endpoint=os.getenv("UPLOAD_ENDPOINT"),
        mqtt_host=os.getenv("MQTT_HOST", "localhost"),
        mqtt_port=int(os.getenv("MQTT_PORT", 1883)),
        crash_topic=os.getenv("CRASH_TOPIC", "events/crash"),
        api_key_topic=os.getenv("API_KEY_TOPIC", "config/api_key"),
        video_device=os.getenv("VIDEO_DEVICE", "/dev/video1"),
        video_width=int(os.getenv("VIDEO_WIDTH", 1280)),
        video_height=int(os.getenv("VIDEO_HEIGHT", 720)),
        video_fps=int(os.getenv("VIDEO_FPS", 30)),
        pre_window_ms=int(os.getenv("PRE_WINDOW_MS", 5000)),
        post_window_ms=int(os.getenv("POST_WINDOW_MS", 5000)),
        retention_margin_ms=int(os.getenv("RETENTION_MARGIN_MS", 5000)),
        fragment_ms=int(os.getenv("FRAGMENT_MS", 1000)),
        recordings_dir=os.getenv("RECORDINGS_DIR", "/var/lib/video-recorder/fragments"),
        clips_dir=os.getenv("CLIPS_DIR", "/var/lib/video-recorder/clips"),
        manifest_path=os.getenv("MANIFEST_PATH", "/var/lib/video-recorder/manifest.json"),
        x_api_key=os.getenv("X_API_KEY", None),
    )

    service = VideoRecorderService(config)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def _stop() -> None:
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _stop)
        except NotImplementedError:
            pass

    task = asyncio.create_task(service.run())
    await stop_event.wait()
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    await service.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
