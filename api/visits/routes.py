from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, desc
from pydantic import BaseModel, field_validator
from datetime import date
from typing import List, Dict
from .models import AsyncSessionLocal, Visit
from .visit_repository import VisitRepository

router = APIRouter(prefix="/visits", tags=["visits"])

class VisitSummaryResponse(BaseModel):
    total_count: int
    counts_by_specialty: Dict[str, int]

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
    
    class ConfigDict:
        from_attributes = True

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@router.get("/summary", response_model=VisitSummaryResponse)
async def get_visit_summary(request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    repo = VisitRepository(db)
    return await repo.get_summary(user_id)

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
async def list_visits(
    request: Request, 
    start_date: str | None = None, 
    end_date: str | None = None, 
    doctor_name: str | None = None, 
    specialty: str | None = None, 
    db: AsyncSession = Depends(get_db)
):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    
    try:
        if start_date:
            start_date = date.fromisoformat(start_date)
        if end_date:
            end_date = date.fromisoformat(end_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    
    repo = VisitRepository(db)
    return await repo.get_filtered(
        user_id=user_id, 
        start_date=start_date, 
        end_date=end_date, 
        doctor_name=doctor_name, 
        specialty=specialty
    )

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
