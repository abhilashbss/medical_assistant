from pydantic import BaseModel, Field
from datetime import date
from typing import Optional

class VisitCreate(BaseModel):
    visit_date: date
    doctor_name: str
    specialty: Optional[str] = None
    facility: Optional[str] = None
    reason: Optional[str] = None
    diagnosis: Optional[str] = None
    notes: Optional[str] = None

    @property
    def visit_date_str(self) -> str:
        return self.visit_date.strftime("%Y-%m-%d")
