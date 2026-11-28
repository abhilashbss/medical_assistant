from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
from uuid import UUID

class MedicationBase(BaseModel):
    drug: str
    dose: str
    frequency: str
    start_date: date
    end_date: Optional[date] = None

class MedicationCreate(MedicationBase):
    pass

class Medication(MedicationBase):
    id: UUID
    visit_id: UUID
