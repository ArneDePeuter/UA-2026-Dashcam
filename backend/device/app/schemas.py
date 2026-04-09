from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from datetime import datetime


class DeviceCreateRequest(BaseModel):
    name: str


class DeviceUpdateRequest(BaseModel):
    name: str


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    device_id: UUID
    user_id: str
    name: str
    x_api_key: str


class DeviceAuthResponse(BaseModel):
    device_id: UUID
    user_id: str




class EventMetadataRequest(BaseModel):
    event_id: str
    reason: str
    timestamp_ms: float = Field(...)
    name: str | None = None
    notes: str | None = None


class AccelerometerSample(BaseModel):
    timestamp_ms: float
    ax: float
    ay: float
    az: float


class AccelerometerUploadRequest(BaseModel):
    event_id: str
    data: list[AccelerometerSample] = Field(..., min_length=1)


class GpsSample(BaseModel):
    timestamp_ms: float
    longitude: float = Field(..., ge=-180, le=180)
    latitude: float = Field(..., ge=-90,  le=90)


class GpsUploadRequest(BaseModel):
    event_id: str
    data: list[GpsSample] = Field(..., min_length=1)


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: str
    device_id: UUID
    user_id: str
    reason: str
    timestamp_ms: float
    received_at: datetime
    name: str | None = None
    notes: str | None = None


class VideoUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_id: str
    device_id: UUID
    file_size_bytes: int
    uploaded_at: datetime


class SensorUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_id: str
    device_id: UUID
    sample_count: int
    uploaded_at: datetime


class VideoInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_path: str
    file_size_bytes: int
    uploaded_at: datetime


class AccelerometerInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_path: str
    sample_count: int
    uploaded_at: datetime


class GpsInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_path: str
    sample_count: int
    uploaded_at: datetime


class CrashSummaryResponse(BaseModel):
    """Data for one crash // Sensor Data, No video //  used for list endpoints"""
    event_id: str
    device_id: UUID
    user_id: str
    reason: str
    timestamp_ms: float
    received_at: datetime
    name: str | None
    notes: str | None
    accelerometer: AccelerometerInfo | None
    gps: GpsInfo | None


class CrashDetailResponse(CrashSummaryResponse):
    """Data for one crash with all associated data including video."""
    video: VideoInfo | None

class CrashUpdateRequest(BaseModel):
    """Crash update"""
    name: str | None = None
    notes: str | None = None