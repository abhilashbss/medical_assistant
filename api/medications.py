from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional
from api.visits.models import AsyncSessionLocal, Medication

router = APIRouter(prefix="/medications", tags=["medications"])

class MedicationCreate(BaseModel):
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None

class MedicationResponse(BaseModel):
    id: int
    user_id: str
    name: str
    dosage: Optional[str]
    frequency: Optional[str]
    duration: Optional[str]

    class Config:
        from_attributes = True

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@router.post("/", response_model=MedicationResponse, status_code=201)
async def create_medication(payload: MedicationCreate, user_id: str = Header(None, alias="user_id"), db: AsyncSession = Depends(get_db)):
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    med = Medication(**payload.model_dump(), user_id=user_id)
    db.add(med)
    await db.commit()
    await db.refresh(med)
    return med

@router.get("/", response_model=List[MedicationResponse])
async def list_medications(user_id: str = Header(None, alias="user_id"), db: AsyncSession = Depends(get_db)):
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    result = await db.execute(select(Medication).where(Medication.user_id == user_id))
    return result.scalars().all()
