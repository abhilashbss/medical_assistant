from pydantic import BaseModel, Field
from typing import Optional, Union
from datetime import date
from uuid import UUID

class MedicationBase(BaseModel):
    name: str
    dosage: str
    frequency: str
    start_date: Union[date, str]
    end_date: Optional[Union[date, str]] = None

class MedicationCreate(MedicationBase):
    pass

class Medication(MedicationBase):
    id: UUID
    visit_id: UUID
