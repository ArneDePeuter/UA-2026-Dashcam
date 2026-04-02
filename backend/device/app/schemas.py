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