from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, Text, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.db import Base


class Device(Base):
    __tablename__ = "devices"

    device_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    x_api_key = Column(String, unique=True, nullable=False, index=True)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("event_id", "device_id", name="uq_event_device"),
        Index("ix_events_event_id", "event_id"),
    )

    # ID so events with same name but different devices can be differentiated
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, nullable=False)
    device_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    reason = Column(String, nullable=False)
    timestamp_ms = Column(Float, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    # Editable meta-data
    name = Column(String, nullable=True)   # filename (override)
    notes = Column(Text, nullable=True)     # notes (text)


class VideoUpload(Base):
    __tablename__ = "video_uploads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, nullable=False, index=True)
    device_id = Column(UUID(as_uuid=True), nullable=False)
    file_path = Column(String, nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    thumbnail_path = Column(String, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AccelerometerUpload(Base):
    __tablename__ = "accelerometer_uploads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, nullable=False, index=True)
    device_id = Column(UUID(as_uuid=True), nullable=False)
    file_path = Column(String, nullable=False)
    sample_count = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class GpsUpload(Base):
    __tablename__ = "gps_uploads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, nullable=False, index=True)
    device_id = Column(UUID(as_uuid=True), nullable=False)
    file_path = Column(String, nullable=False)
    sample_count = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
