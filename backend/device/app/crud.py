from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import secrets

from app.models import Device

from uuid import UUID
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.models import AccelerometerUpload, Event, GpsUpload, VideoUpload
from app.schemas import CrashSummaryResponse, CrashDetailResponse, AccelerometerInfo, GpsInfo, VideoInfo


def generate_api_key() -> str:
    return secrets.token_urlsafe(32)


async def create_device(db: AsyncSession, user_id: str, name: str) -> Device:
    device = Device(
        user_id=user_id,
        name=name,
        x_api_key=generate_api_key(),
    )
    db.add(device)
    await db.commit()
    await db.refresh(device)
    return device


async def list_devices(db: AsyncSession, user_id: str) -> list[Device]:
    result = await db.execute(
        select(Device).where(Device.user_id == user_id)
    )
    return list(result.scalars().all())


async def get_device_by_id(db: AsyncSession, device_id: str) -> Optional[Device]:
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    return result.scalar_one_or_none()


async def get_device_by_id_for_user(db: AsyncSession, device_id: str, user_id: str) -> Optional[Device]:
    result = await db.execute(
        select(Device).where(
            Device.device_id == device_id,
            Device.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def update_device(db: AsyncSession, device: Device, name: str) -> Device:
    device.name = name
    await db.commit()
    await db.refresh(device)
    return device


async def delete_device(db: AsyncSession, device: Device) -> None:
    await db.delete(device)
    await db.commit()


async def get_device_by_api_key(db, api_key: str) -> Optional[Device]:
    result = await db.execute(
        select(Device).where(Device.x_api_key == api_key)
    )
    return result.scalar_one_or_none()



async def upsert_event(db: AsyncSession, *, event_id, device_id: UUID,
                       user_id, reason: str, timestamp_ms: float, name: str, notes: str) -> Event:
    stmt = (pg_insert(Event).values(
            event_id=event_id,
            device_id=device_id,
            user_id=user_id,
            reason=reason,
            timestamp_ms=timestamp_ms,
            name=name,
            notes=notes,
        ).on_conflict_do_update(index_elements=["event_id"], set_={"reason": reason, "timestamp_ms": timestamp_ms, "name": name, "notes": notes})
    )
    await db.execute(stmt)
    await db.commit()

    result = await db.execute(select(Event).where(Event.event_id == event_id))
    return result.scalar_one()


async def record_video_upload(db: AsyncSession, *, event_id, device_id: UUID,
                              file_path: str, file_size_bytes: int) -> VideoUpload:
    row = VideoUpload(
        event_id=event_id,
        device_id=device_id,
        file_path=file_path,
        file_size_bytes=file_size_bytes,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def record_accelerometer_upload(db: AsyncSession, *, event_id, device_id: UUID,
    file_path, sample_count) -> AccelerometerUpload:
    row = AccelerometerUpload(
        event_id=event_id,
        device_id=device_id,
        file_path=file_path,
        sample_count=sample_count,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def record_gps_upload(db: AsyncSession, *, event_id, device_id: UUID,
    file_path, sample_count: int) -> GpsUpload:
    row = GpsUpload(
        event_id=event_id,
        device_id=device_id,
        file_path=file_path,
        sample_count=sample_count,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# Crash read helpers - shared by multiple query functions
# ---------------------------------------------------------------------------

async def _fetch_sensor_maps(db: AsyncSession, event_ids: list[str]) -> tuple[dict, dict, dict]:
    """
    Given a list of event_ids, return three dicts keyed by event_id:
        accel_map   : event_id -> AccelerometerUpload | None
        gps_map     : event_id -> GpsUpload | None
        video_map   : event_id -> VideoUpload | None
    """
    if not event_ids:
        return {}, {}, {}

    accel_rows = (
        await db.execute(
            select(AccelerometerUpload).where(AccelerometerUpload.event_id.in_(event_ids))
        )
    ).scalars().all()

    gps_rows = (
        await db.execute(
            select(GpsUpload).where(GpsUpload.event_id.in_(event_ids))
        )
    ).scalars().all()

    video_rows = (
        await db.execute(
            select(VideoUpload).where(VideoUpload.event_id.in_(event_ids))
        )
    ).scalars().all()

    return (
        {r.event_id: r for r in accel_rows},
        {r.event_id: r for r in gps_rows},
        {r.event_id: r for r in video_rows},
    )


def _to_crash_summary(event: Event, accel_map: dict, gps_map: dict) -> CrashSummaryResponse:
    accel = accel_map.get(event.event_id)
    gps = gps_map.get(event.event_id)
    return CrashSummaryResponse(
        event_id=event.event_id,
        device_id=event.device_id,
        user_id=event.user_id,
        reason=event.reason,
        timestamp_ms=event.timestamp_ms,
        received_at=event.received_at,
        name=event.name,
        notes=event.notes,
        accelerometer=AccelerometerInfo.model_validate(accel) if accel else None,
        gps=GpsInfo.model_validate(gps) if gps else None,
    )


def _to_crash_detail(event: Event, accel_map: dict, gps_map: dict, video_map: dict) -> CrashDetailResponse:
    accel = accel_map.get(event.event_id)
    gps = gps_map.get(event.event_id)
    video = video_map.get(event.event_id)
    return CrashDetailResponse(
        event_id=event.event_id,
        device_id=event.device_id,
        user_id=event.user_id,
        reason=event.reason,
        timestamp_ms=event.timestamp_ms,
        received_at=event.received_at,
        name=event.name,
        notes=event.notes,
        accelerometer=AccelerometerInfo.model_validate(accel) if accel else None,
        gps=GpsInfo.model_validate(gps) if gps else None,
        video=VideoInfo.model_validate(video) if video else None,
    )


# ---------------------------------------------------------------------------
# Crash read queries
# ---------------------------------------------------------------------------

async def get_crashes_for_user(db: AsyncSession, user_id: str ) -> list[CrashSummaryResponse]:
    """All crashes across all devices for a user, without video data."""
    events = (
        await db.execute(
            select(Event)
            .where(Event.user_id == user_id)
            .order_by(Event.timestamp_ms.desc())
        )
    ).scalars().all()

    event_ids = [e.event_id for e in events]
    accel_map, gps_map, _ = await _fetch_sensor_maps(db, event_ids)

    return [_to_crash_summary(e, accel_map, gps_map) for e in events]


async def get_crashes_with_video_for_user(db: AsyncSession, user_id: str) -> list[CrashDetailResponse]:
    """All crashes that have a video upload, across all devices, with full data."""
    # Start from VideoUpload so we only return crashes that actually have a video.
    video_rows = (
        await db.execute(
            select(VideoUpload).where(VideoUpload.device_id.in_(
                select(Device.device_id).where(Device.user_id == user_id)
            ))
        )
    ).scalars().all()

    event_ids = [v.event_id for v in video_rows]
    if not event_ids:
        return []

    events = (
        await db.execute(
            select(Event).where(Event.event_id.in_(event_ids))
            .order_by(Event.timestamp_ms.desc())
        )
    ).scalars().all()

    accel_map, gps_map, video_map = await _fetch_sensor_maps(db, event_ids)
    return [_to_crash_detail(e, accel_map, gps_map, video_map) for e in events]


async def get_crashes_with_video_for_device(db: AsyncSession, device_id: str, user_id: str) -> list[CrashDetailResponse]:
    """All crashes that have a video for a specific device (ownership-checked)."""
    video_rows = (
        await db.execute(
            select(VideoUpload).where(VideoUpload.device_id == device_id)
        )
    ).scalars().all()

    event_ids = [v.event_id for v in video_rows]
    if not event_ids:
        return []

    events = (
        await db.execute(
            select(Event)
            .where(Event.event_id.in_(event_ids), Event.user_id == user_id)
            .order_by(Event.timestamp_ms.desc())
        )
    ).scalars().all()

    accel_map, gps_map, video_map = await _fetch_sensor_maps(
        db, [e.event_id for e in events]
    )

    return [_to_crash_detail(e, accel_map, gps_map, video_map) for e in events]


async def get_crash_detail(db: AsyncSession, event_id: str, user_id: str) -> Optional[CrashDetailResponse]:
    """Full detail for one crash, ownership-checked via user_id."""
    event = (
        await db.execute(
            select(Event).where(Event.event_id == event_id, Event.user_id == user_id)
        )
    ).scalar_one_or_none()

    if event is None:
        return None

    accel_map, gps_map, video_map = await _fetch_sensor_maps(db, [event_id])
    return _to_crash_detail(event, accel_map, gps_map, video_map)


# ---------------------------------------------------------------------------
# Crash metadata update
# ---------------------------------------------------------------------------

async def update_crash_metadata(db: AsyncSession, event: Event, name: Optional[str], notes: Optional[str]) -> Event:
    """Patch name and/or notes on an existing Event; None means 'leave unchanged'."""
    if name is not None:
        event.name = name
    if notes is not None:
        event.notes = notes
    await db.commit()
    await db.refresh(event)
    return event


async def get_event_for_user(db: AsyncSession, event_id: str, user_id: str) -> Optional[Event]:
    result = await db.execute(
        select(Event).where(Event.event_id == event_id, Event.user_id == user_id)
    )
    return result.scalar_one_or_none()