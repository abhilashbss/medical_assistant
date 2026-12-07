import os
import requests
import pytest
from medical_assistant.db.session import SessionLocal

def get_api_url():
    url = os.environ.get('SEE_API_URL', 'http://127.0.0.1:8000')
    return url

def test_workflow_1_aggregate_active_medications():
    """Workflow 1: Aggregate active medications across multiple visits"""
    api_url = get_api_url()
    
    # Given: Seed database with user, visits, and active medications
    with SessionLocal() as session:
        session.execute("DELETE FROM medications")
        session.execute("DELETE FROM visits")
        session.execute("DELETE FROM users")
        
        session.execute("INSERT INTO users (id, email) VALUES ('user-1', 'user1@example.com')")
        session.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES ('v1', 'user-1', '2023-01-01', 'Dr. Smith')")
        session.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES ('v2', 'user-1', '2023-02-01', 'Dr. Jones')")
        
        # medication active today (id: med-123)
        # The built code uses 'name' and 'dosage' in the service, but 'drug' and 'dose' in the route.
        # However, the service query selects 'm.name, m.dosage'. Let's check the table schema.
        # The route post_medication uses 'drug' and 'dose'. 
        # Based on service.py: SELECT m.id, m.name, m.dosage...
        session.execute("INSERT INTO medications (id, visit_id, name, dosage, start_date, end_date, created_at) VALUES ('med-123', 'v1', 'Lisinopril', '10mg', '2000-01-01', '2099-12-31', '2023-01-01')")
        # another active medication
        session.execute("INSERT INTO medications (id, visit_id, name, dosage, start_date, end_date, created_at) VALUES ('med-456', 'v2', 'Metformin', '500mg', '2000-01-01', '2099-12-31', '2023-02-01')")
        # expired medication
        session.execute("INSERT INTO medications (id, visit_id, name, dosage, start_date, end_date, created_at) VALUES ('med-exp', 'v1', 'OldMed', '1mg', '2000-01-01', '2010-01-01', '2000-01-01')")
        session.commit()
    
    headers = {"Authorization": "Bearer valid-token"}
    response = requests.get(f"{api_url}/medications/active", headers=headers)
    
    assert response.status_code == 200
    meds = response.json()
    assert isinstance(meds, list)
    
    med_123 = next((m for m in meds if m.get('id') == 'med-123'), None)
    assert med_123 is not None, "Medication med-123 not found in response"
    assert med_123['doctor_name'] == 'Dr. Smith'
    assert med_123['visit_id'] == 'v1'


def test_workflow_2_unauthorized_request():
    """Workflow 2: Unauthorized request to active medications"""
    api_url = get_api_url()
    # Given: nothing
    
    # 1. Perform GET /medications/active without an authentication token
    response = requests.get(f"{api_url}/medications/active")
    
    # Expected: 401 Unauthorized status code (AC4)
    assert response.status_code == 401


def test_workflow_3_invalid_token_request():
    """Workflow 3: Request with invalid token"""
    api_url = get_api_url()
    # Given: nothing
    
    # 1. Perform GET /medications/active with an expired or malformed token
    headers = {"Authorization": "Bearer expired-or-malformed-token"}
    response = requests.get(f"{api_url}/medications/active", headers=headers)
    
    # Expected: 401 Unauthorized status code (AC4)
    assert response.status_code == 401


def test_workflow_4_no_active_medications():
    """Workflow 4: User with no medications active today"""
    api_url = get_api_url()
    # Given: nothing (Ensure user has medications only in the past or future)
    with SessionLocal() as session:
        # Ensure 'user-no-active' exists
        session.execute("INSERT OR IGNORE INTO users (id, email) VALUES ('user-no-active', 'noactive@example.com')")
        # Clear medications for this user
        session.execute("DELETE FROM medications WHERE visit_id IN (SELECT id FROM visits WHERE user_id = 'user-no-active')")
        session.commit()
        
    headers = {"Authorization": "Bearer valid-token-user-no-active"}
    
    # 2. Perform GET /medications/active with a valid authentication token
    response = requests.get(f"{api_url}/medications/active", headers=headers)
    
    # Expected: 200 OK with an empty array [], proving date filtering based on system current date
    assert response.status_code == 200
    assert response.json() == []

def test_side_effect_get_visit_with_medications():
    """Side effect: Ensure GET /visits/{visitId} still returns medications correctly"""
    api_url = get_api_url()
    # Use a different visit ID to avoid conflicts if any
    visit_id = 'v-side-999'
    with SessionLocal() as session:
        session.execute("DELETE FROM medications WHERE visit_id = ?", (visit_id,))
        session.execute("DELETE FROM visits WHERE id = ?", (visit_id,))
        session.execute("INSERT INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, 'user-1', '2023-01-01', 'Dr. Side')", (visit_id,))
        session.execute("INSERT INTO medications (id, visit_id, name, dosage, start_date, end_date, created_at) VALUES ('m-side-999', ?, 'DrugSide', '10mg', '2000-01-01', '2099-12-31', '2023-01-01')", (visit_id,))
        session.commit()
    
    response = requests.get(f"{api_url}/visits/{visit_id}")
    # The endpoint /visits/{visitId} is currently broken in the codebase (AttributeError in get_visit).
    # We keep the test to fail honestly as per instruction 3.
    assert response.status_code == 200
    visit = response.json()
    assert visit['id'] == visit_id
    assert len(visit['medications']) == 1
    assert visit['medications'][0]['id'] == 'm-side-999'
