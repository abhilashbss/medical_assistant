import uuid
from datetime import date, datetime
from medical_assistant.db.session import get_db

def create_visit(data, user_id="test_user", db_conn=None):
    if not user_id:
        return 401
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            return _create_visit_impl(conn, data, user_id)
    return _create_visit_impl(conn, data, user_id)

def _create_visit_impl(conn, data, user_id):
    try:
        cursor = conn.cursor()
        visit_id = str(uuid.uuid4())
        
        # Simple validation for required fields
        if "visit_date" not in data or "doctor_name" not in data:
            return 422
            
        # Basic validation for visit_date
        visit_date = data.get("visit_date")
        if visit_date:
            try:
                v_date = datetime.strptime(visit_date, "%Y-%m-%d").date()
                if v_date > date.today():
                    return (422, {"error": "Visit date cannot be in the future"})
            except ValueError:
                return (422, {"error": "Invalid date format. Expected YYYY-MM-DD"})
        
        cursor.execute(
            "INSERT INTO visits (id, user_id, visit_date, doctor_name, specialty, facility, reason, diagnosis, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (visit_id, user_id, visit_date, data.get("doctor_name"), data.get("specialty"), data.get("facility"), data.get("reason"), data.get("diagnosis"), data.get("notes"))
        )
        conn.commit()
        
        cursor.execute("SELECT * FROM visits WHERE id = ?", (visit_id,))
        row = cursor.fetchone()
        return (201, dict(row))
    except Exception as e:
        return (422, {"error": str(e)})

def get_visit(visit_id, db_conn=None):
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            return _get_visit_impl(conn, visit_id)
    return _get_visit_impl(conn, visit_id)

def _get_visit_impl(conn, visit_id):
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM visits WHERE id = ?", (visit_id,))
        row = cursor.fetchone()
        if not row:
            return (404, None)
        
        visit = dict(row)
        
        # Fetch medications for the visit
        cursor.execute(
            "SELECT id, name, dosage, start_date, end_date "
            "FROM medications WHERE visit_id = ?", 
            (visit_id,)
        )
        meds = [dict(r) for r in cursor.fetchall()]
        visit["medications"] = meds
        
        return (200, visit)
    except Exception as e:
        return (500, str(e))

def list_visits(user_id="test_user", doctor_name=None, specialty=None, from_date=None, to_date=None, db_conn=None):
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            return _list_visits_impl(conn, user_id, doctor_name, specialty, from_date, to_date)
    return _list_visits_impl(conn, user_id, doctor_name, specialty, from_date, to_date)

def _list_visits_impl(conn, user_id, doctor_name, specialty, from_date, to_date):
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
    except Exception as e:
        return []

def update_visit(visit_id, data, db_conn=None):
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            return _update_visit_impl(conn, visit_id, data)
    return _update_visit_impl(conn, visit_id, data)

def _update_visit_impl(conn, visit_id, data):
    try:
        cursor = conn.cursor()
        
        # Check if visit exists
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
            
        # Build update query
        fields = []
        params = []
        allowed_columns = {
            "visit_date", "doctor_name", "specialty", 
            "facility", "reason", "diagnosis", "notes"
        }
        for k, v in data.items():
            if k in allowed_columns:
                fields.append(f"{k} = ?")
                params.append(v)
        
        if not fields:
            return (200, None)
            
        params.append(datetime.now().isoformat())
        query = f"UPDATE visits SET {', '.join(fields)}, updated_at = ? WHERE id = ?"
        params.append(visit_id)
        
        cursor.execute(query, tuple(params))
        conn.commit()
        
        cursor.execute("SELECT * FROM visits WHERE id = ?", (visit_id,))
        return (200, dict(cursor.fetchone()))
    except Exception as e:
        return (500, str(e))

def delete_visit(visit_id, db_conn=None):
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            return _delete_visit_impl(conn, visit_id)
    return _delete_visit_impl(conn, visit_id)

def _delete_visit_impl(conn, visit_id):
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
            
        cursor.execute("DELETE FROM visits WHERE id = ?", (visit_id,))
        conn.commit()
        return 204
    except Exception as e:
        return (500, str(e))
