from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime

Base = declarative_base()

from pydantic import BaseModel, ConfigDict
from typing import Optional

class MedicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: str
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None

class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    visit_date = Column(Date, nullable=False)
    doctor_name = Column(String, nullable=False)
    specialty = Column(String, nullable=False)
    facility = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    diagnosis = Column(String, nullable=False)
    notes = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    medications = relationship("VisitMedication", back_populates="visit")

class Medication(Base):
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    dosage = Column(String)
    frequency = Column(String)
    duration = Column(String)
    created_at = Column(DateTime, server_default=func.now())

    visit_links = relationship("VisitMedication", back_populates="medication")

class VisitMedication(Base):
    __tablename__ = "visit_medications"

    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), primary_key=True)
    medication_id = Column(Integer, ForeignKey("medications.id", ondelete="CASCADE"), primary_key=True)

    visit = relationship("Visit", back_populates="medications")
    medication = relationship("Medication", back_populates="visit_links")

class VisitAttachment(Base):
    __tablename__ = "visit_attachments"

    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(Integer, ForeignKey("visits.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, nullable=False, index=True)
    filename = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String, nullable=False)
    uploaded_at = Column(DateTime, server_default=func.now())

    visit = relationship("Visit", backref="attachments")

DATABASE_URL = "sqlite+aiosqlite:///./test_functional.db"

engine = create_async_engine(DATABASE_URL)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
