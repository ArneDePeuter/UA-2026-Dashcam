import asyncio
import json
import os
from pathlib import Path


UPLOAD_DIR = Path(os.getenv("STORAGE_DIR", "/backend/storage"))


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