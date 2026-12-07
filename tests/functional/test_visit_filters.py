import pytest
import httpx
import os
import uuid
from datetime import date

# Use the environment variable provided by RunCtl for the API URL
API_URL = os.getenv("SEE_API_URL", "http://127.0.0.1:8000")

@pytest.fixture
async def client():
    async with httpx.AsyncClient(base_url=API_URL) as client:
        yield client

@pytest.fixture
async def seed_data(client):
    # User A visits
    visits_a = [
        {"visit_date": "2023-01-01", "doctor_name": "Dr. Smith", "specialty": "Cardiology", "facility": "City Hosp", "reason": "Checkup", "diagnosis": "Healthy", "notes": "N/A"},
        {"visit_date": "2023-05-01", "doctor_name": "Dr. Jones", "specialty": "Neurology", "facility": "City Hosp", "reason": "Headache", "diagnosis": "Migraine", "notes": "N/A"},
        {"visit_date": "2023-03-01", "doctor_name": "Dr. Smith", "specialty": "Cardiology", "facility": "City Hosp", "reason": "Followup", "diagnosis": "Healthy", "notes": "N/A"},
    ]
    for v in visits_a:
        await client.post("/visits/", headers={"user_id": "user_a"}, json=v)
        
    # User B visits (overlapping)
    visits_b = [
        {"visit_date": "2023-01-01", "doctor_name": "Dr. Smith", "specialty": "Cardiology", "facility": "City Hosp", "reason": "Checkup", "diagnosis": "Healthy", "notes": "N/A"},
    ]
    for v in visits_b:
        await client.post("/visits/", headers={"user_id": "user_b"}, json=v)
        
    return {"user_a": "user_a", "user_b": "user_b"}

@pytest.mark.asyncio
async def test_date_filter(client, seed_data):
    """A user sees only visits within the specified date range."""
    response = await client.get("/visits/?start_date=2023-02-01&end_date=2023-04-01", headers={"user_id": "user_a"})
    assert response.status_code == 200
    data = response.json()
    assert any(v['visit_date'] == "2023-03-01" for v in data)
    assert all(v['visit_date'] == "2023-03-01" for v in data)

@pytest.mark.asyncio
async def test_doctor_filter(client, seed_data):
    """A user sees visits matching a partial doctor name search."""
    response = await client.get("/visits/?doctor_name=Smi", headers={"user_id": "user_a"})
    assert response.status_code == 200
    data = response.json()
    assert any("Smith" in v['doctor_name'] for v in data)
    assert all("Smith" in v['doctor_name'] for v in data)

@pytest.mark.asyncio
async def test_specialty_filter(client, seed_data):
    """A user sees visits matching an exact specialty."""
    response = await client.get("/visits/?specialty=Neurology", headers={"user_id": "user_a"})
    assert response.status_code == 200
    data = response.json()
    assert any(v['specialty'] == "Neurology" for v in data)
    assert all(v['specialty'] == "Neurology" for v in data)

@pytest.mark.asyncio
async def test_chronological_order(client, seed_data):
    """A user sees their visit history listed from newest to oldest."""
    response = await client.get("/visits/", headers={"user_id": "user_a"})
    assert response.status_code == 200
    data = response.json()
    
    assert len(data) > 1
    visit_dates = [v['visit_date'] for v in data]
    assert visit_dates == sorted(visit_dates, reverse=True)

@pytest.mark.asyncio
async def test_user_isolation(client, seed_data):
    """A user cannot see another user's visits even when using filters that would match them."""
    response = await client.get("/visits/?doctor_name=Smith&start_date=2023-01-01&end_date=2023-01-01", headers={"user_id": "user_a"})
    assert response.status_code == 200
    data = response.json()
    assert all(v['user_id'] == "user_a" for v in data)

@pytest.mark.asyncio
async def test_invalid_date_params(client, seed_data):
    """A user receives a 400 error when providing an invalid date format."""
    response = await client.get("/visits/?start_date=invalid-date", headers={"user_id": "user_a"})
    assert response.status_code == 400


