import uuid
from typing import List, Optional, Dict, Any
from medical_assistant.api.visits.models import VisitCreate

class VisitRepository:
    def __init__(self, db):
        self.db = db

    async def create(self, user_id: str, visit_data: VisitCreate) -> Dict[str, Any]:
        visit_id = str(uuid.uuid4())
        # We use the model's property for the date string to ensure format
        visit_date = visit_data.visit_date_str if hasattr(visit_data, 'visit_date_str') else visit_data.visit_date.isoformat()
        
        await self.db.execute(
            "INSERT INTO visits (id, user_id, visit_date, doctor_name, specialty, facility, reason, diagnosis, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (visit_id, user_id, visit_date, visit_data.doctor_name, visit_data.specialty, visit_data.facility, visit_data.reason, visit_data.diagnosis, visit_data.notes)
        )
        await self.db.commit()
        
        async with self.db.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row)

    async def get_by_id(self, visit_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        async with self.db.execute("SELECT * FROM visits WHERE id = ? AND user_id = ?", (visit_id, user_id)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            
            visit = dict(row)
            async with self.db.execute(
                "SELECT id, drug, dose, frequency, start_date, end_date FROM medications WHERE visit_id = ?", 
                (visit_id,)
            ) as cursor:
                meds = [dict(r) for r in await cursor.fetchall()]
                visit["medications"] = meds
            return visit

    async def update(self, visit_id: str, user_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        # Verify ownership
        async with self.db.execute("SELECT id FROM visits WHERE id = ? AND user_id = ?", (visit_id, user_id)) as cursor:
            if not await cursor.fetchone():
                return None
        
        fields = []
        params = []
        allowed_columns = {"visit_date", "doctor_name", "specialty", "facility", "reason", "diagnosis", "notes"}
        for k, v in data.items():
            if k in allowed_columns:
                fields.append(f"{k} = ?")
                params.append(v)
        
        if not fields:
            return None
        
        import datetime
        params.append(datetime.datetime.now().isoformat())
        query = f"UPDATE visits SET {', '.join(fields)}, updated_at = ? WHERE id = ?"
        params.append(visit_id)
        
        await self.db.execute(query, tuple(params))
        await self.db.commit()
        
        async with self.db.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row)

    async def delete(self, visit_id: str, user_id: str) -> bool:
        async with self.db.execute("SELECT id FROM visits WHERE id = ? AND user_id = ?", (visit_id, user_id)) as cursor:
            if not await cursor.fetchone():
                return False
        
        await self.db.execute("DELETE FROM visits WHERE id = ?", (visit_id,))
        await self.db.commit()
        return True

    async def list_visits(self, user_id: str) -> Dict[str, List[Dict[str, Any]]]:
        async with self.db.execute("SELECT * FROM visits WHERE user_id = ? ORDER BY visit_date DESC", (user_id,)) as cursor:
            visits = [dict(r) for r in await cursor.fetchall()]
            return {"visits": visits}
