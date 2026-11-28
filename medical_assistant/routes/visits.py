import uuid
from medical_assistant.db.session import get_db
from datetime import datetime

def create_visit(data, user_id="test_user", db_conn=None):
    conn = db_conn or get_db()
    try:
        cursor = conn.cursor()
        visit_id = str(uuid.uuid4())
        
        # Basic validation for visit_date to match schema CHECK constraint
        visit_date = data.get("visit_date")
        
        cursor.execute(
            "INSERT INTO visits (id, user_id, visit_date, doctor_name, specialty, facility, reason, diagnosis, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (visit_id, user_id, visit_date, data.get("doctor_name"), data.get("specialty"), data.get("facility"), data.get("reason"), data.get("diagnosis"), data.get("notes"))
        )
        conn.commit()
        
        cursor.execute("SELECT * FROM visits WHERE id = ?", (visit_id,))
        row = cursor.fetchone()
        return (201, dict(row))
    except Exception as e:
        return (422, str(e))
    finally:
        if not db_conn:
            conn.close()

def get_visit(visit_id, db_conn=None):
    conn = db_conn or get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM visits WHERE id = ?", (visit_id,))
        row = cursor.fetchone()
        if not row:
            return 404, None
        
        visit = dict(row)
        
        # Fetch medications for the visit
        cursor.execute("SELECT * FROM medications WHERE visit_id = ?", (visit_id,))
        meds = [dict(r) for r in cursor.fetchall()]
        visit["medications"] = meds
        
        return 200, visit
    finally:
        if not db_conn:
            conn.close()

def list_visits(user_id="test_user", doctor_name=None, specialty=None, from_date=None, to_date=None, db_conn=None):
    conn = db_conn or get_db()
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM visits WHERE user_id = ?"
        params = [user_id]
        
        if doctor_name:
            query += " AND doctor_name = ?"
            params.append(doctor_name)
        if specialty:
            query += " AND specialty = ?"
            params.append(specialty)
        if from_date:
            query += " AND visit_date >= ?"
            params.append(from_date)
        if to_date:
            query += " AND visit_date <= ?"
            params.append(to_date)
            
        query += " ORDER BY visit_date DESC"
        
        cursor.execute(query, tuple(params))
        return [dict(r) for r in cursor.fetchall()]
    finally:
        if not db_conn:
            conn.close()

def update_visit(visit_id, data, db_conn=None):
    conn = db_conn or get_db()
    try:
        cursor = conn.cursor()
        
        # Check if visit exists
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
            
        allowed_fields = ["visit_date", "doctor_name", "specialty", "facility", "reason", "diagnosis", "notes"]
        fields = []
        params = []
        for k, v in data.items():
            if k in allowed_fields:
                fields.append(f"{k} = ?")
                params.append(v)
        
        if not fields:
            return 200
            
        params.append(datetime.now().isoformat())
        query = f"UPDATE visits SET {', '.join(fields)}, updated_at = ? WHERE id = ?"
        params.append(visit_id)
        
        cursor.execute(query, tuple(params))
        conn.commit()
        return 200
    finally:
        if not db_conn:
            conn.close()


def delete_visit(visit_id, db_conn=None):
    conn = db_conn or get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
            
        cursor.execute("DELETE FROM visits WHERE id = ?", (visit_id,))
        conn.commit()
        return 204
    finally:
        if not db_conn:
            conn.close()
