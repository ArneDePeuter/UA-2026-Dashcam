from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import Optional
import secrets
import shutil

from app.models import Device
from fastapi import Request

from uuid import UUID
from sqlalchemy import select, tuple_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.models import AccelerometerUpload, Event, GpsUpload, VideoUpload
from app.schemas import CrashSummaryResponse, CrashDetailResponse, AccelerometerInfo, GpsInfo, VideoInfo, \
    AccelerometerInfoWithData, AccelerometerSampleOut, GpsInfoWithData, GpsSampleOut, CrashDetailWithSensorDataResponse
from app import storage as _storage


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
    device_id = device.device_id

    event_ids_result = await db.execute(select(Event.event_id).where(Event.device_id == device_id))
    event_ids = [row[0] for row in event_ids_result.all()]

    if event_ids:
        for model in (VideoUpload, AccelerometerUpload, GpsUpload):
            await db.execute(
                delete(model).where(
                    model.event_id.in_(event_ids),
                    model.device_id == device_id,
                )
            )
        await db.execute(delete(Event).where(Event.device_id == device_id))

    await db.delete(device)
    await db.commit()

    device_dir = _storage.UPLOAD_DIR / str(device_id)
    if device_dir.exists():
        shutil.rmtree(device_dir, ignore_errors=True)


async def get_device_by_api_key(db, api_key: str) -> Optional[Device]:
    result = await db.execute(
        select(Device).where(Device.x_api_key == api_key)
    )
    return result.scalar_one_or_none()


async def upsert_event(db: AsyncSession, *, event_id: str, device_id: UUID, user_id: str, reason: str,
                       timestamp_ms: float, name: Optional[str],notes: Optional[str]) -> Event:
    stmt = (pg_insert(Event).values(
            event_id=event_id,
            device_id=device_id,
            user_id=user_id,
            reason=reason,
            timestamp_ms=timestamp_ms,
            name=name,
            notes=notes,
        ).on_conflict_do_update(
            constraint="uq_event_device",
            set_={"reason": reason, "timestamp_ms": timestamp_ms},
        )
    )
    await db.execute(stmt)
    await db.commit()
    result = await db.execute(select(Event).where(Event.event_id == event_id, Event.device_id == device_id))
    return result.scalar_one()


async def record_video_upload(db: AsyncSession, *, event_id, device_id: UUID,
    file_path: str, file_size_bytes: int, thumbnail_path: str | None) -> VideoUpload:
    row = VideoUpload(
        event_id=event_id,
        device_id=device_id,
        file_path=file_path,
        file_size_bytes=file_size_bytes,
        thumbnail_path=thumbnail_path,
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


async def _fetch_sensor_maps(db: AsyncSession, event_ids: list[str]) -> tuple[dict, dict]:
    """Return (accel_map, gps_map) keyed by (event_id, device_id)."""
    if not event_ids:
        return {}, {}

    accel_rows = (await db.execute(
            select(AccelerometerUpload).where(AccelerometerUpload.event_id.in_(event_ids))
        )).scalars().all()

    gps_rows = (
        await db.execute(
            select(GpsUpload).where(GpsUpload.event_id.in_(event_ids))
        )).scalars().all()

    return (
        {(r.event_id, r.device_id): r for r in accel_rows},
        {(r.event_id, r.device_id): r for r in gps_rows},
    )


async def _fetch_all_maps(db: AsyncSession, event_ids: list[str]) -> tuple[dict, dict, dict]:
    """Return (accel_map, gps_map, video_map) keyed by (event_id, device_id)."""
    if not event_ids:
        return {}, {}, {}

    accel_map, gps_map = await _fetch_sensor_maps(db, event_ids)
    video_rows = (
        await db.execute(
            select(VideoUpload).where(VideoUpload.event_id.in_(event_ids))
        )).scalars().all()

    return accel_map, gps_map, {(r.event_id, r.device_id): r for r in video_rows}



def _build_video_info(event: Event, video: Optional[VideoUpload], request: Request) -> Optional[VideoInfo]:
    if video is None:
        return None
    return VideoInfo(
        id=video.id,
        file_size_bytes=video.file_size_bytes,
        uploaded_at=video.uploaded_at,
        video_url=str(
            request.url_for("download_crash_video", device_id=str(event.device_id), event_id=event.event_id)
        ),
        thumbnail_url=(
            str(request.url_for("get_crash_thumbnail", device_id=str(event.device_id), event_id=event.event_id))
            if video.thumbnail_path else None
        ),
    )

def _to_crash_summary(event: Event, accel_map: dict, gps_map: dict) -> CrashSummaryResponse:
    key = (event.event_id, event.device_id)
    accel: AccelerometerUpload | None = accel_map.get(key)
    gps: GpsUpload | None = gps_map.get(key)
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


def _crash_detail(event: Event, accel_map: dict, gps_map: dict, video_map: dict, request: Request) -> CrashDetailResponse:
    key = (event.event_id, event.device_id)
    accel: AccelerometerUpload | None = accel_map.get(key)
    gps: GpsUpload | None = gps_map.get(key)
    video: VideoUpload | None = video_map.get(key)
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
        video=_build_video_info(event, video, request),
    )


def _crash_detail_with_sensor_data(
    event: Event,
    accel_map: dict,
    gps_map: dict,
    video_map: dict,
    request: Request,
    accel_data: list[dict] | None,
    gps_data: list[dict] | None,
) -> CrashDetailWithSensorDataResponse:
    """Build a :class:`CrashDetailWithSensorDataResponse` that embeds the raw
    accelerometer and GPS sample arrays alongside the standard metadata fields.

    Called exclusively by the single-crash GET endpoint.  The ``accel_data``
    and ``gps_data`` parameters are the parsed JSON arrays returned by
    :func:`storage.load_accelerometer` / :func:`storage.load_gps`; pass
    ``None`` when a sensor file is absent or unreadable.

    :param event:       ORM Event row for this crash.
    :param accel_map:   Mapping of ``(event_id, device_id)`` → AccelerometerUpload.
    :param gps_map:     Mapping of ``(event_id, device_id)`` → GpsUpload.
    :param video_map:   Mapping of ``(event_id, device_id)`` → VideoUpload.
    :param request:     FastAPI request used to build absolute video/thumbnail URLs.
    :param accel_data:  List of accelerometer sample dicts, or None.
    :param gps_data:    List of GPS sample dicts ordered by timestamp_ms, or None.
    """
    key = (event.event_id, event.device_id)
    accel: AccelerometerUpload | None = accel_map.get(key)
    gps: GpsUpload | None = gps_map.get(key)
    video: VideoUpload | None = video_map.get(key)

    accel_info: AccelerometerInfoWithData | None = None
    if accel is not None:
        accel_samples = (
            [AccelerometerSampleOut(**s) for s in accel_data]
            if accel_data is not None
            else None
        )
        accel_info = AccelerometerInfoWithData(
            id=accel.id,
            sample_count=accel.sample_count,
            uploaded_at=accel.uploaded_at,
            data=accel_samples,
        )

    gps_info: GpsInfoWithData | None = None
    if gps is not None:
        gps_samples = (
            [GpsSampleOut(**s) for s in gps_data]
            if gps_data is not None
            else None
        )
        gps_info = GpsInfoWithData(
            id=gps.id,
            sample_count=gps.sample_count,
            uploaded_at=gps.uploaded_at,
            data=gps_samples,
        )

    return CrashDetailWithSensorDataResponse(
        event_id=event.event_id,
        device_id=event.device_id,
        user_id=event.user_id,
        reason=event.reason,
        timestamp_ms=event.timestamp_ms,
        received_at=event.received_at,
        name=event.name,
        notes=event.notes,
        accelerometer=accel_info,
        gps=gps_info,
        video=_build_video_info(event, video, request),
    )


# ---------------------------------------------------------------------------
# Crash read queries
# ---------------------------------------------------------------------------

async def get_crashes_for_user(db: AsyncSession, user_id: str) -> tuple[list[Event], dict, dict]:
    events = (
        await db.execute(
            select(Event).where(Event.user_id == user_id).order_by(Event.timestamp_ms.desc())
        )).scalars().all()

    accel_map, gps_map = await _fetch_sensor_maps(db, [e.event_id for e in events])
    return list(events), accel_map, gps_map


async def get_crashes_with_video_for_user(db: AsyncSession, user_id: str) -> tuple[list[Event], dict, dict, dict]:
    video_rows = (
        await db.execute(
            select(VideoUpload).where(
                VideoUpload.device_id.in_(
                    select(Device.device_id).where(Device.user_id == user_id)
                )
            )
        )
    ).scalars().all()

    if not video_rows:
        return [], {}, {}, {}

    pairs = [(v.event_id, v.device_id) for v in video_rows]
    events = (
        await db.execute(
            select(Event)
            .where(tuple_(Event.event_id, Event.device_id).in_(pairs))
            .order_by(Event.timestamp_ms.desc())
        )).scalars().all()

    accel_map, gps_map, video_map = await _fetch_all_maps(db, [e.event_id for e in events])
    return list(events), accel_map, gps_map, video_map


async def get_crashes_with_video_for_device(db: AsyncSession, device_id: str, user_id: str) -> tuple[list[Event], dict, dict, dict]:
    video_rows = (
        await db.execute(
            select(VideoUpload).where(VideoUpload.device_id == device_id)
        )).scalars().all()

    if not video_rows:
        return [], {}, {}, {}

    pairs = [(v.event_id, v.device_id) for v in video_rows]
    events = (
        await db.execute(select(Event).where(
                tuple_(Event.event_id, Event.device_id).in_(pairs),
                Event.user_id == user_id,
            ).order_by(Event.timestamp_ms.desc())
        )).scalars().all()

    accel_map, gps_map, video_map = await _fetch_all_maps(db, [e.event_id for e in events])
    return list(events), accel_map, gps_map, video_map


async def get_crash_detail(db: AsyncSession, event_id: str, device_id: UUID, user_id: str) -> Optional[tuple[Event, dict, dict, dict]]:
    event = (await db.execute(select(Event).where(
                Event.event_id == event_id,
                Event.device_id == device_id,
                Event.user_id == user_id,
            )
        )).scalar_one_or_none()

    if event is None:
        return None

    accel_map, gps_map, video_map = await _fetch_all_maps(db, [event_id])
    return event, accel_map, gps_map, video_map


async def get_video_upload_for_event(db: AsyncSession, event_id: str, device_id: UUID, user_id: str) -> Optional[VideoUpload]:
    result = await db.execute(select(VideoUpload).join(
            Event, (Event.event_id == VideoUpload.event_id) & (Event.device_id == VideoUpload.device_id),
        ).where(
            VideoUpload.event_id == event_id,
            VideoUpload.device_id == device_id,
            Event.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def get_event_for_user(db: AsyncSession, event_id: str, device_id: UUID, user_id: str) -> Optional[Event]:
    result = await db.execute(
        select(Event).where(
            Event.event_id == event_id,
            Event.device_id == device_id,
            Event.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Crash metadata update
# ---------------------------------------------------------------------------

async def update_crash_metadata(db: AsyncSession, event: Event, name: Optional[str], notes: Optional[str]) -> Event:
    if name is not None:
        event.name = name
    if notes is not None:
        event.notes = notes
    await db.commit()
    await db.refresh(event)
    return event