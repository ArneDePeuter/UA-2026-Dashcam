import asyncio
import json
import os
import uuid
from pathlib import Path
from typing import Any

import aiohttp

_QUEUE_DIR = Path(os.getenv("UPLOAD_QUEUE_DIR", "/data/upload_queue"))
_RETRY_INTERVAL_S = int(os.getenv("UPLOAD_RETRY_INTERVAL_S", "60"))


async def _try_post_json(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
) -> bool:
    async with session.post(url, json=body, headers=headers) as resp:
        if resp.status == 201:
            return True
        print(f"Upload rejected: {resp.status} {resp.reason}")
        return False


async def _try_post_video(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict[str, str],
    clip_path: str,
    event_id: str,
) -> bool:
    path = Path(clip_path)
    if not path.exists():
        # Clip file is gone — no point retrying, treat as permanently failed.
        print(f"Clip file missing, dropping from queue: {clip_path}")
        return True
    form = aiohttp.FormData()
    form.add_field("event_id", event_id)
    with path.open("rb") as f:
        form.add_field("file", f, filename=path.name, content_type="application/octet-stream")
        async with session.post(url, data=form, headers=headers) as resp:
            if resp.status == 201:
                return True
            body = await resp.text()
            print(f"Upload rejected: {resp.status} {resp.reason} - {body}")
            return False


def _enqueue(entry: dict[str, Any]) -> None:
    _QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    (_QUEUE_DIR / f"{uuid.uuid4()}.json").write_text(json.dumps(entry))
    print(f"Upload queued for retry (type={entry.get('type')})")


async def upload_json(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
) -> None:
    """POST JSON body; on any failure save to the filesystem queue for later retry."""
    try:
        if await _try_post_json(session, url, headers, body):
            return
    except Exception as e:
        print(f"Upload error: {e}")
    _enqueue({"type": "json", "url": url, "headers": headers, "body": body})


async def upload_video(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict[str, str],
    clip_path: str,
    event_id: str,
) -> None:
    """POST multipart video; on any failure save to the filesystem queue for later retry."""
    try:
        if await _try_post_video(session, url, headers, clip_path, event_id):
            return
    except Exception as e:
        print(f"Upload error: {e}")
    _enqueue({"type": "video", "url": url, "headers": headers, "clip_path": clip_path, "event_id": event_id})


async def retry_loop() -> None:
    """Background task: scan the queue directory and retry pending uploads."""
    while True:
        await asyncio.sleep(_RETRY_INTERVAL_S)
        if not _QUEUE_DIR.exists():
            continue

        queue_files = sorted(_QUEUE_DIR.glob("*.json"))
        if not queue_files:
            continue

        print(f"Retrying {len(queue_files)} queued upload(s)")
        async with aiohttp.ClientSession() as session:
            for qf in queue_files:
                try:
                    entry = json.loads(qf.read_text())
                    t = entry.get("type")
                    if t == "json":
                        ok = await _try_post_json(session, entry["url"], entry["headers"], entry["body"])
                    elif t == "video":
                        ok = await _try_post_video(session, entry["url"], entry["headers"], entry["clip_path"], entry["event_id"])
                    else:
                        print(f"Unknown queue entry type '{t}', dropping")
                        ok = True
                    if ok:
                        qf.unlink()
                        print(f"Retry succeeded, removed: {qf.name}")
                except Exception as e:
                    print(f"Retry error for {qf.name}: {e}")
