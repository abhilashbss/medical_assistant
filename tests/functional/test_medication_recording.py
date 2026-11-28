import os
import pytest
import requests
import uuid
import sqlite3

APP_URL = os.environ.get('SEE_APP_URL')
if not APP_URL:
    # For local development/testing where app might be started manually
    APP_URL = 'http://127.0.0.1:8000'


def get_db_connection():
    """
    Returns a connection to the application database.
    Uses the application's own database configuration.
    """
    try:
        import medical_assistant.db.session as session
        db_url = getattr(session, 'DATABASE_URL', None)
        if db_url:
            return sqlite3.connect(db_url)
    except Exception:
        pass
    
    # Fallback to common locations if session.DATABASE_URL is not set
    for name in ["app.db", "database.db", "medical_assistant.db"]:
        if os.path.exists(name):
            return sqlite3.connect(name)
            
    raise RuntimeError("Could not find application database file for verification.")

def create_visit():
    """
    Creates a Visit record in the database and returns its ID.
    This is used to set up the happy path for recording medications.
    """
    visit_id = str(uuid.uuid4())
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Insert into 'visits' table. We assume user_id is required.
        cursor.execute(
            "INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, ?, ?, ?)",
            (visit_id, str(uuid.uuid4()), "2023-10-01", "Dr. Smith")
        )
        conn.commit()
    finally:
        conn.close()
        
    return visit_id

def test_u1_c1_record_medication_success():
    """Given a valid visit ID, a user can record multiple distinct medications and the system persists each correctly."""
    visit_id = create_visit()
    
    medications = [
        {
            "drug": "Amoxicillin",
            "dose": "500mg",
            "frequency": "Three times daily",
            "start_date": "2023-10-01"
        },
        {
            "drug": "Lisinopril",
            "dose": "10mg",
            "frequency": "Once daily",
            "start_date": "2023-10-05"
        }
    ]
    
    created_ids = []
    for payload in medications:
        response = requests.post(f"{APP_URL}/visits/{visit_id}/medications", json=payload)
        assert response.status_code == 201
        created_ids.append(response.json().get("id"))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    for med_id, payload in zip(created_ids, medications):
        cursor.execute("SELECT id, drug, dose, frequency, start_date FROM medications WHERE id = ?", (med_id,))
        row = cursor.fetchone()
        
        assert row is not None, f"Medication record {med_id} was not persisted"
        assert row[1] == payload["drug"]
        assert row[2] == payload["dose"]
        assert row[3] == payload["frequency"]
        assert row[4] == payload["start_date"]
        
    conn.close()

def test_u1_c2_record_medication_with_end_date():
    """Given a valid visit ID, a user can record a medication with an end_date and the system returns 201."""
    visit_id = create_visit()
    payload = {
        "drug": "Amoxicillin",
        "dose": "500mg",
        "frequency": "Three times daily",
        "start_date": "2023-10-01",
        "end_date": "2023-10-10"
    }
    response = requests.post(f"{APP_URL}/visits/{visit_id}/medications", json=payload)
    assert response.status_code == 201
    
    med_id = response.json().get("id")
    assert med_id is not None
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, end_date FROM medications WHERE id = ?", (med_id,))
    row = cursor.fetchone()
    conn.close()
    
    assert row is not None
    assert row[0] == med_id, "The ID in the database does not match the ID returned by the API"
    assert row[1] == payload["end_date"]

def test_u1_c3_record_medication_invalid_visit():
    """Given a visit ID that does not exist, attempting to record a medication returns a 404."""
    visit_id = str(uuid.uuid4()) 
    payload = {
        "drug": "Amoxicillin",
        "dose": "500mg",
        "frequency": "Three times daily",
        "start_date": "2023-10-01"
    }
    response = requests.post(f"{APP_URL}/visits/{visit_id}/medications", json=payload)
    assert response.status_code == 404

def test_u1_c4_record_medication_missing_fields():
    """Given a request to record a medication missing required fields, the API returns a 400."""
    visit_id = create_visit()
    required_fields = ["drug", "dose", "frequency", "start_date"]
    
    # Base valid payload
    base_payload = {
        "drug": "Amoxicillin",
        "dose": "500mg",
        "frequency": "Three times daily",
        "start_date": "2023-10-01"
    }

    for field in required_fields:
        payload = base_payload.copy()
        del payload[field]
        response = requests.post(f"{APP_URL}/visits/{visit_id}/medications", json=payload)
        assert response.status_code == 400, f"Expected 400 when missing field: {field}"

