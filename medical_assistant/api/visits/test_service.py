import pytest
from unittest.mock import MagicMock, patch
from medical_assistant.api.visits.service import get_active_medications
from datetime import date, datetime, timedelta

@pytest.fixture
def mock_session(mocker):
    mock_sess = mocker.patch("medical_assistant.api.visits.service.SessionLocal")
    session_instance = MagicMock()
    mock_sess.return_value.__enter__.return_value = session_instance
    return session_instance

def test_get_active_medications_range(mock_session):
    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    
    # Mock sqlite3.Row behavior by using a dict-like object
    class MockRow(dict):
        def __getitem__(self, key):
            return super().__getitem__(key)

    mock_session.execute.return_value = [
        MockRow({"id": "m1", "name": "Med A", "dosage": "10mg", "start_date": yesterday, "end_date": tomorrow, "created_at": datetime.now(), "visit_id": "v1", "doctor_name": "Dr. Smith"}),
    ]
    
    results = get_active_medications("user1")
    assert len(results) == 1
    assert results[0]["name"] == "Med A"

def test_get_active_medications_join_integrity(mock_session):
    class MockRow(dict):
        def __getitem__(self, key):
            return super().__getitem__(key)

    mock_session.execute.return_value = [
        MockRow({"id": "m1", "name": "Med A", "dosage": "10mg", "start_date": date.today(), "end_date": date.today(), "created_at": datetime.now(), "visit_id": "v1", "doctor_name": "Dr. Smith"}),
    ]
    
    results = get_active_medications("user1")
    assert results[0]["visit_id"] == "v1"
    assert results[0]["doctor_name"] == "Dr. Smith"

def test_get_active_medications_empty(mock_session):
    mock_session.execute.return_value = []
    
    results = get_active_medications("user1")
    assert results == []

def test_get_active_medications_sorting(mock_session):
    now = datetime.now()
    past = now - timedelta(days=1)
    
    class MockRow(dict):
        def __getitem__(self, key):
            return super().__getitem__(key)

    mock_session.execute.return_value = [
        MockRow({"id": "m2", "name": "Med B", "dosage": "20mg", "start_date": date.today(), "end_date": date.today(), "created_at": now, "visit_id": "v2", "doctor_name": "Dr. Jones"}),
        MockRow({"id": "m1", "name": "Med A", "dosage": "10mg", "start_date": date.today(), "end_date": date.today(), "created_at": past, "visit_id": "v1", "doctor_name": "Dr. Smith"}),
    ]
    
    results = get_active_medications("user1")
    assert results[0]["id"] == "m2"
    assert results[1]["id"] == "m1"
