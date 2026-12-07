from sqlalchemy import Column, Integer, String, Date, DateTime, func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime

Base = declarative_base()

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

DATABASE_URL = "sqlite+aiosqlite:///./test.db"
engine = create_async_engine(DATABASE_URL)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        # In a real app, we'd use Alembic or run the SQL file.
        # For this unit, we'll ensure the table exists.
        await conn.run_sync(Base.metadata.create_all)
