from fastapi import APIRouter, Depends, HTTPException, Response, Header
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from typing import Annotated
import jwt

from app.db import get_db
from app.schemas import RegisterRequest, TokenResponse
from app.crud import create_user, get_user_by_email
from app.auth import verify_password, create_token, validate_token


router = APIRouter()


@router.post("/register", response_model=TokenResponse)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    try:
        user = await create_user(db, payload.email, payload.password)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")

    token = create_token(str(user.user_id))
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: AsyncSession = Depends(get_db)):
    user = await get_user_by_email(db, form_data.username)
    if user is None or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(str(user.user_id))
    return TokenResponse(access_token=token)


@router.get("/validate")
async def validate(response: Response, authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(401)

    token = authorization.split()[1]

    try:
        user_id = validate_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, detail="Invalid token")

    response.headers["X-User-ID"] = user_id

    return {"valid": True}
