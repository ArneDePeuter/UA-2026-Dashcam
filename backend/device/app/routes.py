from fastapi import APIRouter, Depends, HTTPException, Header, status, File, Form, UploadFile, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
import os

from app import storage
from app.db import get_db
from app.schemas import DeviceCreateRequest, DeviceUpdateRequest, DeviceResponse, DeviceAuthResponse
from app.crud import (create_device, list_devices, get_device_by_id_for_user, update_device, delete_device, get_device_by_api_key,
                      get_crashes_for_user, get_crashes_with_video_for_user, get_crashes_with_video_for_device,
                      get_crash_detail, update_crash_metadata, get_event_for_user, get_video_upload_for_event,
                      _to_crash_summary, _crash_detail, _crash_detail_with_sensor_data)
from app.auth import CurrentUser

from app.crud import record_accelerometer_upload, record_gps_upload, record_video_upload, upsert_event
from app.models import Device
from app.schemas import (AccelerometerUploadRequest, EventMetadataRequest, EventResponse, GpsUploadRequest,
    SensorUploadResponse, VideoUploadResponse, CrashSummaryResponse, CrashDetailResponse,
    CrashUpdateRequest, CrashDetailWithSensorDataResponse)


router = APIRouter(prefix="/devices", tags=["Devices"])
router_backend = APIRouter(prefix="/backend", tags=["Backend"])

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


@router_backend.post("/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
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
        name=payload.name,
        notes=payload.notes,
    )
    return event


@router_backend.post("/video", response_model=VideoUploadResponse, status_code=status.HTTP_201_CREATED)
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

    device_id_str = str(device.device_id)
    file_path, file_size = await storage.save_video(str(device.device_id), event_id, content)
    # Try thumbnail extraction, a failure doesn't block upload though.
    thumbnail_path = await storage.save_thumbnail(device_id_str, event_id, content)

    record = await record_video_upload(
        db,
        event_id=event_id,
        device_id=device.device_id,
        file_path=file_path,
        file_size_bytes=file_size,
        thumbnail_path=thumbnail_path,
    )
    return record


@router_backend.post("/accelerometer", response_model=SensorUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_accelerometer(
    payload: AccelerometerUploadRequest,
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db),
) -> SensorUploadResponse:
    data = [s.model_dump() for s in payload.data]

    file_path = await storage.save_accelerometer(str(device.device_id), payload.event_id, data)

    record = await record_accelerometer_upload(
        db,
        event_id=payload.event_id,
        device_id=device.device_id,
        file_path=file_path,
        sample_count=len(data),
    )
    return record


@router_backend.post("/gps", response_model=SensorUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_gps(
    payload: GpsUploadRequest,
    device: Device = Depends(_resolve_device),
    db: AsyncSession = Depends(get_db),
) -> SensorUploadResponse:

    data = [s.model_dump() for s in payload.data]
    file_path = await storage.save_gps(str(device.device_id), payload.event_id, data)

    record = await record_gps_upload(
        db,
        event_id=payload.event_id,
        device_id=device.device_id,
        file_path=file_path,
        sample_count=len(data),
    )
    return record


@router_backend.get("/crashes", response_model=list[CrashSummaryResponse], summary="All crashes across all devices (no video)")
async def list_crashes(
        user: CurrentUser,
        db: AsyncSession = Depends(get_db),
):
    """
    Returns every recorded crash for the authenticated user, across all their devices.
    Supplies Sensor metadata (accelerometer, GPS) where available; video is excluded.
    """
    events, accel_map, gps_map = await get_crashes_for_user(db, user.sub)
    return [_to_crash_summary(e, accel_map, gps_map) for e in events]


@router_backend.get("/videos", response_model=list[CrashDetailResponse], summary="All crashes that have a video, across all devices")
async def list_videos(
        request: Request,
        user: CurrentUser,
        db: AsyncSession = Depends(get_db),
):
    """
    Returns every crash that has an associated video upload, across all devices, including GPS and accelerometer metadata if present.
    """
    events, accel_map, gps_map, video_map = await get_crashes_with_video_for_user(db, user.sub)
    return [_crash_detail(e, accel_map, gps_map, video_map, request) for e in events]


@router_backend.get("/crashes/{device_id}/{event_id}", response_model=CrashDetailWithSensorDataResponse, summary="Full detail for a single crash")
async def get_crash(
    device_id: UUID,
    event_id: str,
    request: Request,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Returns complete information for one crash event on a specific device,
    including the raw accelerometer sample array and GPS track points so the
    frontend can render a time-series plot and a route map without additional
    round-trips.

    The ``accelerometer.data`` field contains every (timestamp_ms, ax, ay, az)
    sample in recording order.  The ``gps.data`` field contains every
    (timestamp_ms, latitude, longitude) point sorted by timestamp_ms ascending.
    Both fields are ``null`` when no upload was recorded for that sensor or when
    the stored file cannot be read from disk.
    """
    result = await get_crash_detail(db, event_id, device_id, user.sub)
    if result is None:
        raise HTTPException(status_code=404, detail="Crash not found")
    event, accel_map, gps_map, video_map = result

    # Load the actual sensor data files from storage (returns None when absent)
    accel_data = await storage.load_accelerometer(str(device_id), event_id)
    gps_data   = await storage.load_gps(str(device_id), event_id)

    return _crash_detail_with_sensor_data(event, accel_map, gps_map, video_map, request, accel_data, gps_data)


@router_backend.get("/crashes/{device_id}/{event_id}/video", summary="Download the video file for a crash", name="download_crash_video")
async def download_crash_video(
        device_id: UUID,
        event_id: str,
        user: CurrentUser,
        db: AsyncSession = Depends(get_db),
):
    """
    Streams the MP4 video file associated with the given crash event. Returns 404 if the crash does not exist,
    does not belong to the user or has no video upload recorded.
    """
    video = await get_video_upload_for_event(db, event_id, device_id, user.sub)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not os.path.exists(video.file_path):
        raise HTTPException(status_code=404, detail="Video file missing from storage")
    return FileResponse(
        path=video.file_path,
        media_type="video/mp4",
        filename=f"{event_id}.mp4",
    )

@router_backend.get("/crashes/{device_id}/{event_id}/thumbnail", summary="Thumbnail image for a crash video", name="get_crash_thumbnail")
async def get_crash_thumbnail(
    device_id: UUID,
    event_id: str,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Returns JPEG thumbnail which is automatically extracted from the first frame of the video (upon upoload)"""
    video = await get_video_upload_for_event(db, event_id, device_id, user.sub)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not video.thumbnail_path or not os.path.exists(video.thumbnail_path):
        raise HTTPException(status_code=404, detail="Thumbnail not available")
    return FileResponse(
        path=video.thumbnail_path,
        media_type="image/jpeg",
        filename=f"{event_id}_thumbnail.jpg",
    )


@router_backend.put("/crashes/{device_id}/{event_id}", response_model=EventResponse, summary="Update name and/or notes on a crash")
async def patch_crash(
        device_id: UUID,
        event_id: str,
        payload: CrashUpdateRequest,
        user: CurrentUser,
        db: AsyncSession = Depends(get_db),
):
    """
    Allows to add/change name and/or notes of an event.
    """
    event = await get_event_for_user(db, event_id, device_id, user.sub)
    if event is None:
        raise HTTPException(status_code=404, detail="Crash not found")
    return await update_crash_metadata(db, event, payload.name, payload.notes)


@router_backend.get("/{device_id}/videos", response_model=list[CrashDetailResponse], summary="All crashes with a video for a single device")
async def list_device_videos(
        device_id: UUID,
        request: Request,
        user: CurrentUser,
        db: AsyncSession = Depends(get_db),
):
    """
    Same as `GET /devices/videos` but scoped to a single device. Returns 404 if the device does not belong to the authenticated user.
    """
    device = await get_device_by_id_for_user(db, str(device_id), user.sub)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    events, accel_map, gps_map, video_map = await get_crashes_with_video_for_device(
        db, str(device_id), user.sub
    )
    return [_crash_detail(e, accel_map, gps_map, video_map, request) for e in events]


