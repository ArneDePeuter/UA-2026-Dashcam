from fastapi import APIRouter, Depends, HTTPException, Header, status, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app import storage
from app.db import get_db
from app.schemas import DeviceCreateRequest, DeviceUpdateRequest, DeviceResponse, DeviceAuthResponse
from app.crud import create_device, list_devices, get_device_by_id_for_user, update_device, delete_device, get_device_by_api_key
from app.auth import CurrentUser

from app.crud import record_accelerometer_upload, record_gps_upload, record_video_upload, upsert_event
from app.models import Device
from app.schemas import (AccelerometerUploadRequest, EventMetadataRequest, EventResponse, GpsUploadRequest,
    SensorUploadResponse, VideoUploadResponse )


router = APIRouter(tags=["Devices"])


@router.post("/", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def add_device(
    payload: DeviceCreateRequest,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    device = await create_device(db, user.sub, payload.name)
    return device


@router.get("/", response_model=list[DeviceResponse])
async def get_devices(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    return await list_devices(db, user.sub)


@router.put("/{device_id}", response_model=DeviceResponse)
async def edit_device(
    device_id: UUID,
    payload: DeviceUpdateRequest,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    device = await get_device_by_id_for_user(db, str(device_id), user.sub)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    return await update_device(db, device, payload.name)


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_device(
    device_id: UUID,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    device = await get_device_by_id_for_user(db, str(device_id), user.sub)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    await delete_device(db, device)


@router.get("/resolve", response_model=DeviceAuthResponse)
async def resolve_api_key(
    x_api_key: str = Header(...),
    db: AsyncSession = Depends(get_db),
):
    device = await get_device_by_api_key(db, x_api_key)

    if device is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return {
        "device_id": device.device_id,
        "user_id": device.user_id,
    }


# ==
# BACKEND API
# ==

# 500 MB hard cap on video uploads (can always change without issue I think?)
_MAX_VIDEO_BYTES = 500 * 1024 * 1024


async def _resolve_device(
        x_api_key: str = Header(...),
    db: AsyncSession = Depends(get_db)) -> Device:
    device = await get_device_by_api_key(db, x_api_key)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    return device


@router.post("/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def upload_event_metadata(
    payload: EventMetadataRequest,
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db)) -> EventResponse:
    event = await upsert_event(
        db,
        event_id=payload.event_id,
        device_id=device.device_id,
        user_id=device.user_id,
        reason=payload.reason,
        timestamp_ms=payload.timestamp_ms,
    )
    return event


@router.post("/video", response_model=VideoUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    event_id: str = Form(...),
    file: UploadFile = File(...),
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db)
) -> VideoUploadResponse:
    """Accept a multipart upload containing an MP4 file"""
    if not (file.filename or "").lower().endswith(".mp4"):
        raise HTTPException(status_code=400, detail="Only .mp4 files are accepted")

    content = await file.read()
    if len(content) > _MAX_VIDEO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {_MAX_VIDEO_BYTES // (1024 * 1024)} MB",
        )

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    file_path, file_size = await storage.save_video(
        str(device.device_id), event_id, content
    )

    record = await record_video_upload(
        db,
        event_id=event_id,
        device_id=device.device_id,
        file_path=file_path,
        file_size_bytes=file_size,
    )
    return record


@router.post("/accelerometer", response_model=SensorUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_accelerometer(
    payload: AccelerometerUploadRequest,
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db),
) -> SensorUploadResponse:
    data = [s.model_dump() for s in payload.data]

    file_path = await storage.save_accelerometer(
        str(device.device_id), payload.event_id, data
    )

    record = await record_accelerometer_upload(
        db,
        event_id=payload.event_id,
        device_id=device.device_id,
        file_path=file_path,
        sample_count=len(data),
    )
    return record


@router.post("/gps", response_model=SensorUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_gps(
    payload: GpsUploadRequest,
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db),
) -> SensorUploadResponse:

    data = [s.model_dump() for s in payload.data]

    file_path = await storage.save_gps(
        str(device.device_id), payload.event_id, data
    )

    record = await record_gps_upload(
        db,
        event_id=payload.event_id,
        device_id=device.device_id,
        file_path=file_path,
        sample_count=len(data),
    )
    return record