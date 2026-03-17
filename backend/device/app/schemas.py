from pydantic import BaseModel, ConfigDict
from uuid import UUID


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