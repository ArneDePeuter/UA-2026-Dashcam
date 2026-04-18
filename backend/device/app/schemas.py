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
    file_size_bytes: int
    uploaded_at: datetime
    video_url: str
    thumbnail_url: str | None = None


class AccelerometerSampleOut(BaseModel):
    """A single accelerometer reading as stored on disk."""

    timestamp_ms: float
    ax: float
    ay: float
    az: float


class GpsSampleOut(BaseModel):
    """A single GPS reading as stored on disk."""

    timestamp_ms: float
    longitude: float
    latitude: float


class AccelerometerInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sample_count: int
    uploaded_at: datetime


class AccelerometerInfoWithData(AccelerometerInfo):
    """AccelerometerInfo extended with the actual sample data.

    Returned only by the single-crash detail endpoint so that callers
    can render a time-series plot without a second round-trip.
    The ``data`` field mirrors the JSON array written by
    :func:`storage.save_accelerometer` and is ``None`` when the file
    cannot be read (e.g. missing from disk).
    """

    data: list[AccelerometerSampleOut] | None = None


class GpsInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sample_count: int
    uploaded_at: datetime


class GpsInfoWithData(GpsInfo):
    """GpsInfo extended with the actual GPS track points.

    Returned only by the single-crash detail endpoint so that callers
    can render the route on a map without a second round-trip.
    Points are ordered by ``timestamp_ms`` ascending so the array
    represents the path in travel order.
    The ``data`` field is ``None`` when the file cannot be read.
    """

    data: list[GpsSampleOut] | None = None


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


class CrashDetailWithSensorDataResponse(BaseModel):
    """Full detail for a single crash including actual sensor sample arrays.

    Extends :class:`CrashDetailResponse` by replacing the plain
    :class:`AccelerometerInfo` / :class:`GpsInfo` metadata objects with
    :class:`AccelerometerInfoWithData` / :class:`GpsInfoWithData` which embed
    the raw sample arrays.  Only returned by the single-crash GET endpoint
    ``GET /backend/crashes/{device_id}/{event_id}`` — list endpoints continue
    to use :class:`CrashDetailResponse` to avoid large payloads.
    """

    event_id: str
    device_id: UUID
    user_id: str
    reason: str
    timestamp_ms: float
    received_at: datetime
    name: str | None
    notes: str | None
    accelerometer: AccelerometerInfoWithData | None
    gps: GpsInfoWithData | None
    video: VideoInfo | None

class CrashUpdateRequest(BaseModel):
    """Crash update"""
    name: str | None = None
    notes: str | None = None
