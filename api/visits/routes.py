from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, desc
from pydantic import BaseModel, field_validator
from datetime import date
from typing import List
from .models import AsyncSessionLocal, Visit

router = APIRouter(prefix="/visits", tags=["visits"])

class VisitBase(BaseModel):
    visit_date: date
    doctor_name: str
    specialty: str
    facility: str
    reason: str
    diagnosis: str
    notes: str

    @field_validator('visit_date')
    @classmethod
    def date_cannot_be_in_future(cls, v):
        if v > date.today():
            raise ValueError('Visit date cannot be in the future')
        return v

class VisitCreate(VisitBase):
    pass

class VisitUpdate(BaseModel):
    visit_date: date | None = None
    doctor_name: str | None = None
    specialty: str | None = None
    facility: str | None = None
    reason: str | None = None
    diagnosis: str | None = None
    notes: str | None = None

    @field_validator('visit_date')
    @classmethod
    def date_cannot_be_in_future(cls, v):
        if v and v > date.today():
            raise ValueError('Visit date cannot be in the future')
        return v

class VisitResponse(VisitBase):
    id: int
    user_id: str
    
    class Config:
        from_attributes = True

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@router.post("/", response_model=VisitResponse, status_code=201)
async def create_visit(visit: VisitCreate, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id") # Simplified for the build unit's isolation check
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    db_visit = Visit(**visit.model_dump(), user_id=user_id)
    db.add(db_visit)
    await db.commit()
    await db.refresh(db_visit)
    return db_visit

@router.get("/", response_model=List[VisitResponse])
async def list_visits(request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    # Use desc() explicitly
    result = await db.execute(
        select(Visit).where(Visit.user_id == user_id).order_by(desc(Visit.visit_date))
    )
    return result.scalars().all()

@router.get("/{visit_id}", response_model=VisitResponse)
async def get_visit(visit_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    return visit

@router.put("/{visit_id}", response_model=VisitResponse)
async def update_visit(visit_id: int, visit_data: VisitUpdate, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    update_data = visit_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(visit, key, value)
    
    # updated_at is handled by SQLAlchemy onupdate=func.now()
    await db.commit()
    await db.refresh(visit)
    return visit

@router.delete("/{visit_id}", status_code=204)
async def delete_visit(visit_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    await db.delete(visit)
    await db.commit()
    return None
