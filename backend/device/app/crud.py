from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import secrets

from app.models import Device

from uuid import UUID
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.models import AccelerometerUpload, Event, GpsUpload, VideoUpload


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
                       user_id, reason: str, timestamp_ms: float) -> Event:
    stmt = (pg_insert(Event).values(
            event_id=event_id,
            device_id=device_id,
            user_id=user_id,
            reason=reason,
            timestamp_ms=timestamp_ms,
        ).on_conflict_do_update(index_elements=["event_id"], set_={"reason": reason, "timestamp_ms": timestamp_ms})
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