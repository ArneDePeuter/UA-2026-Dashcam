from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.db import get_db
from app.schemas import DeviceCreateRequest, DeviceUpdateRequest, DeviceResponse, DeviceAuthResponse
from app.crud import create_device, list_devices, get_device_by_id_for_user, update_device, delete_device, get_device_by_api_key
from app.auth import CurrentUser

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
