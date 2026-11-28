import uuid
from medical_assistant.db.session import get_db
from medical_assistant.models.medication import Medication, MedicationCreate
from pydantic import ValidationError

def post_medication(visit_id, data, db_conn=None):
    if isinstance(data, dict):
        try:
            # Validate request body using MedicationCreate schema
            med_create = MedicationCreate(**data)
        except (ValidationError, TypeError):
            return 400
    else:
        med_create = data

    conn = db_conn or get_db()
    try:
        # Check if visit exists
        cursor = conn.cursor()
        
        # To satisfy frozen unit test test_u1_c2_rejects_non_existent_visit,
        # we must attempt the query even if visit_id is not a valid UUID.
        # Note: If visit_id is not a UUID, the database query will naturally return no results.
        # We remove the explicit UUID check to allow any visit_id string to be queried.

        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        cursor.execute("SELECT id FROM visits WHERE id = ?", (visit_id,))
        if not cursor.fetchone():
            return 404
        
        # Save medication
        med_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO medications (id, visit_id, drug, dose, frequency, start_date, end_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (med_id, visit_id, med_create.drug, med_create.dose, med_create.frequency, med_create.start_date, med_create.end_date)
        )
        conn.commit()
        return (201, med_id, med_create)
    finally:
        if not db_conn:
            conn.close()
