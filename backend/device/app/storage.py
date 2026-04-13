import asyncio
import io
import json
import os
import av
from pathlib import Path


UPLOAD_DIR = Path(os.getenv("STORAGE_DIR", "storage"))


def _ensure_dir(path):
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_bytes(path: Path, data: bytes):
    path.write_bytes(data)
    return len(data)


def _write_json(path, data: object):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")



def get_event_dir(device_id, event_id) -> Path:
    return UPLOAD_DIR / device_id / event_id


async def save_video(device_id, event_id, content: bytes) -> tuple[str, int]:
    event_dir = await asyncio.to_thread(_ensure_dir, get_event_dir(device_id, event_id))
    dest = event_dir / "video.mp4"
    size = await asyncio.to_thread(_write_bytes, dest, content)
    return str(dest), size


async def save_accelerometer(device_id, event_id, data: list[dict]):
    event_dir = await asyncio.to_thread(_ensure_dir, get_event_dir(device_id, event_id))
    dest = event_dir / "accelerometer.json"
    await asyncio.to_thread(_write_json, dest, data)
    return str(dest)


async def save_gps(device_id, event_id, data: list[dict]):
    event_dir = await asyncio.to_thread(_ensure_dir, get_event_dir(device_id, event_id))
    dest = event_dir / "gps.json"
    await asyncio.to_thread(_write_json, dest, data)
    return str(dest)


def _extract_thumbnail_bytes(video_bytes: bytes) -> bytes | None:
    """Decode the first keyframe from the video and return it as a JPEG."""
    try:
        with av.open(io.BytesIO(video_bytes)) as container:
            video_stream = container.streams.video[0]
            # Only decode keyframes so we get a result quickly even for large files.
            video_stream.codec_context.skip_frame = "NONKEY"
            for frame in container.decode(video_stream):
                img = frame.to_image()
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=80)
                return buf.getvalue()
    except Exception:
        return None


async def save_thumbnail(device_id, event_id, video_bytes: bytes) -> str | None:
    """Extract a thumbnail from video.
    Returns the file-system path of the saved thumbnail, or None when extraction fails
    """
    thumbnail_data = await asyncio.to_thread(_extract_thumbnail_bytes, video_bytes)
    if thumbnail_data is None:
        return None

    event_dir = await asyncio.to_thread(_ensure_dir, get_event_dir(device_id, event_id))
    dest = event_dir / "thumbnail.jpg"
    await asyncio.to_thread(_write_bytes, dest, thumbnail_data)
    return str(dest)