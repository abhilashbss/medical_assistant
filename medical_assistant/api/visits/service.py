from typing import List
from datetime import date
from medical_assistant.db.session import SessionLocal

def get_active_medications(user_id: str) -> List[dict]:
    """
    Retrieve medications active today for the user by joining with visits.
    Filters for start_date <= CURRENT_DATE <= end_date.
    Returns results sorted by created_at DESC.
    """
    with SessionLocal() as session:
        query = """
            SELECT 
                m.id, m.name, m.dosage, m.start_date, m.end_date, m.created_at, 
                v.id as visit_id, v.doctor_name
            FROM medications m
            JOIN visits v ON m.visit_id = v.id
            WHERE v.user_id = ?
              AND m.start_date <= date('now') 
              AND m.end_date >= date('now')
            ORDER BY m.created_at DESC
        """
        
        result = session.execute(query, (user_id,))
        meds = []
        for row in result:
            meds.append({
                "id": row["id"],
                "name": row["name"],
                "visit_id": row["visit_id"],
                "doctor_name": row["doctor_name"]
            })
        return meds
