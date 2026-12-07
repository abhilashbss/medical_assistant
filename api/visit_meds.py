from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel
from typing import List
from api.visits.models import AsyncSessionLocal, Visit, Medication, VisitMedication

router = APIRouter(prefix="/visits", tags=["visit-medications"])

class MedicationResponse(BaseModel):
    id: int
    user_id: str
    name: str
    dosage: str | None = None
    frequency: str | None = None
    duration: str | None = None

    class Config:
        from_attributes = True

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@router.post("/{visit_id}/medications", status_code=201)
async def link_medication(visit_id: int, medication_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")

    # Verify visit existence and ownership
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")

    # Verify medication existence and ownership
    result = await db.execute(select(Medication).where(Medication.id == medication_id))
    medication = result.scalar_one_or_none()
    if not medication or medication.user_id != user_id:
        raise HTTPException(status_code=404, detail="Medication not found")

    # Check for duplicate linkage
    result = await db.execute(
        select(VisitMedication).where(
            VisitMedication.visit_id == visit_id, 
            VisitMedication.medication_id == medication_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Medication already linked to this visit")

    link = VisitMedication(visit_id=visit_id, medication_id=medication_id)
    db.add(link)
    await db.commit()
    return {"message": "Medication linked successfully"}

@router.get("/{visit_id}/medications", response_model=List[MedicationResponse])
async def get_visit_medications(visit_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")

    # Verify visit existence and ownership
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")

    # Get all linked medications
    result = await db.execute(
        select(Medication).join(VisitMedication).where(VisitMedication.visit_id == visit_id)
    )
    return result.scalars().all()

@router.delete("/{visit_id}/medications/{med_id}", status_code=204)
async def unlink_medication(visit_id: int, med_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")

    # Verify visit ownership
    result = await db.execute(select(Visit).where(Visit.id == visit_id))
    visit = result.scalar_one_or_none()
    if not visit or visit.user_id != user_id:
        raise HTTPException(status_code=404, detail="Visit not found")

    # Verify medication ownership
    result = await db.execute(select(Medication).where(Medication.id == med_id))
    medication = result.scalar_one_or_none()
    if not medication or medication.user_id != user_id:
        raise HTTPException(status_code=404, detail="Medication not found")

    # Delete the link
    result = await db.execute(
        delete(VisitMedication).where(
            VisitMedication.visit_id == visit_id, 
            VisitMedication.medication_id == med_id
        )
    )
    await db.commit()
    return None
