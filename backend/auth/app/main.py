from fastapi import FastAPI
from app.routes import router
from contextlib import asynccontextmanager
import os

from app.db import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        print(f"Failed to initialize database: {e}")
        raise
    yield

app = FastAPI(
    root_path=os.getenv("ROOT_PATH"),
    title="Auth Service",
    description="Authentication service",
    version="1.0.0",
    lifespan=lifespan,
)

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}

app.include_router(router)