import uuid
from medical_assistant.db.session import get_db
from medical_assistant.models.medication import Medication, MedicationCreate
from pydantic import ValidationError

def post_medication(visit_id, data, db_conn=None):
    if db_conn:
        conn = db_conn
    else:
        with get_db() as conn:
            # Check if visit exists
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
            if not cursor.fetchone():
                return 404
            
            # Validate request body
            if isinstance(data, dict):
                try:
                    med_create = MedicationCreate(**data)
                except (ValidationError, TypeError):
                    return 400
            else:
                med_create = data

            # Save medication
            med_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO medications (id, visit_id, name, dosage, frequency, start_date, end_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (med_id, visit_id, med_create.name, med_create.dosage, med_create.frequency, med_create.start_date, med_create.end_date)
            )
            conn.commit()
            return (201, med_id, med_create)

    # If db_conn was provided, we need to handle the logic outside the 'with' block
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
        
        if isinstance(data, dict):
            try:
                med_create = MedicationCreate(**data)
            except (ValidationError, TypeError):
                return 400
        else:
            med_create = data

        med_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO medications (id, visit_id, name, dosage, frequency, start_date, end_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (med_id, visit_id, med_create.name, med_create.dosage, med_create.frequency, med_create.start_date, med_create.end_date)
        )
        conn.commit()
        return (201, med_id, med_create)
    except Exception as e:
        return (500, str(e))
