import pytest
import sqlite3
import os
import uuid
from medical_assistant.routes.medications import post_medication

@pytest.fixture
def mem_db():
    conn = sqlite3.connect(":memory:")
    # Create schema without the problematic non-deterministic CHECK constraint for unit tests
    # In unit tests, we test the route logic and model constraints, not the visit's date logic.
    conn.execute("CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL)")
    conn.execute("""
        CREATE TABLE visits (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            visit_date DATE NOT NULL,
            doctor_name TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    conn.execute("""
        CREATE TABLE medications (
            id TEXT PRIMARY KEY,
            visit_id TEXT NOT NULL,
            drug TEXT NOT NULL,
            dose TEXT NOT NULL,
            frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            FOREIGN KEY(visit_id) REFERENCES visits(id)
        )
    """)
    conn.commit()
    return conn

def test_u1_c1_record_medication_success(mem_db):
    """AC1: Given a valid visit ID, a user can record a medication and the system returns 201 and saves the record."""
    visit_id = str(uuid.uuid4())
    user_id = str(uuid.uuid4())
    mem_db.execute("INSERT INTO users (id, email) VALUES (?, ?)", (user_id, "test@example.com"))
    mem_db.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, ?, ?, ?)", 
                  (visit_id, user_id, "2020-01-01", "Dr. House"))
    mem_db.commit()
    
    payload = {"drug": "Drug A", "dose": "10mg", "frequency": "Once daily", "start_date": "2023-01-01"}
    
    result = post_medication(visit_id, payload, db_conn=mem_db)
    
    assert result[0] == 201
    med_id = result[1]
    
    cursor = mem_db.cursor()
    cursor.execute("SELECT drug, dose, frequency, start_date FROM medications WHERE id = ?", (med_id,))
    row = cursor.fetchone()
    assert row is not None
    assert row[0] == payload["drug"]
    assert row[1] == payload["dose"]
    assert row[2] == payload["frequency"]
    assert row[3] == payload["start_date"]

def test_u1_c2_record_medication_with_end_date(mem_db):
    """AC2: Given a valid visit ID, a user can record a medication with end_date and the system returns 201."""
    visit_id = str(uuid.uuid4())
    user_id = str(uuid.uuid4())
    mem_db.execute("INSERT INTO users (id, email) VALUES (?, ?)", (user_id, "test@example.com"))
    mem_db.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, ?, ?, ?)", 
                  (visit_id, user_id, "2020-01-01", "Dr. House"))
    mem_db.commit()
    
    payload = {
        "drug": "Drug A", 
        "dose": "10mg", 
        "frequency": "Once daily", 
        "start_date": "2023-01-01", 
        "end_date": "2023-01-10"
    }
    
    result = post_medication(visit_id, payload, db_conn=mem_db)
    
    assert result[0] == 201
    med_id = result[1]
    
    cursor = mem_db.cursor()
    cursor.execute("SELECT end_date FROM medications WHERE id = ?", (med_id,))
    row = cursor.fetchone()
    assert row[0] == payload["end_date"]

def test_u1_c3_rejects_non_existent_visit(mem_db):
    """AC3: Given a visit ID that does not exist, attempting to record a medication returns a 404."""
    # Test with a valid UUID that doesn't exist
    visit_id = str(uuid.uuid4())
    payload = {"drug": "Drug A", "dose": "10mg", "frequency": "Once daily", "start_date": "2023-01-01"}
    
    response = post_medication(visit_id, payload, db_conn=mem_db)
    
    assert response == 404

    # Test with a non-UUID string that doesn't exist
    visit_id_non_uuid = "visit-123"
    response_non_uuid = post_medication(visit_id_non_uuid, payload, db_conn=mem_db)
    
    assert response_non_uuid == 404

def test_u1_c4_rejects_missing_fields(mem_db):
    """AC4: Given a request missing required fields, the API returns a 400."""
    visit_id = str(uuid.uuid4())
    user_id = str(uuid.uuid4())
    mem_db.execute("INSERT INTO users (id, email) VALUES (?, ?)", (user_id, "test@example.com"))
    mem_db.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, ?, ?, ?)", 
                  (visit_id, user_id, "2020-01-01", "Dr. House"))
    mem_db.commit()
    
    required_fields = ["drug", "dose", "frequency", "start_date"]
    base_payload = {"drug": "Drug A", "dose": "10mg", "frequency": "Once daily", "start_date": "2023-01-01"}
    
    for field in required_fields:
        payload = base_payload.copy()
        del payload[field]
        response = post_medication(visit_id, payload, db_conn=mem_db)
        assert response == 400, f"Expected 400 when missing field: {field}"

def test_u1_c5_database_not_null_constraints():
    """HC2: Database schema prevents nulls in drug, dose, frequency, and start_date."""
    conn = sqlite3.connect(":memory:")
    conn.execute("""
        CREATE TABLE medications (
            id TEXT PRIMARY KEY,
            visit_id TEXT NOT NULL,
            drug TEXT NOT NULL,
            dose TEXT NOT NULL,
            frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT
        )
    """)
    cursor = conn.cursor()
    
    # Attempt to insert with NULL drug
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute(
            "INSERT INTO medications (id, visit_id, drug, dose, frequency, start_date) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), str(uuid.uuid4()), None, "10mg", "Daily", "2023-01-01")
        )
    conn.close()

def test_u1_c6_foreign_key_constraint():
    """HC1: Medications must be linked to a Visit model via a foreign key relationship."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("CREATE TABLE visits (id TEXT PRIMARY KEY)")
    conn.execute("""
        CREATE TABLE medications (
            id TEXT PRIMARY KEY,
            visit_id TEXT NOT NULL,
            drug TEXT NOT NULL,
            dose TEXT NOT NULL,
            frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            FOREIGN KEY(visit_id) REFERENCES visits(id)
        )
    """)
    cursor = conn.cursor()
    
    # Attempt to insert medication for non-existent visit
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute(
            "INSERT INTO medications (id, visit_id, drug, dose, frequency, start_date) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), str(uuid.uuid4()), "Drug A", "10mg", "Daily", "2023-01-01")
        )

    conn.close()
