import pytest
import pytest_asyncio
import httpx
import os
import uuid
from datetime import date

# These constants are provided by the environment when the app is running
API_URL = os.getenv("SEE_API_URL", "http://127.0.0.1:8000")

@pytest_asyncio.fixture
async def api_client():
    async with httpx.AsyncClient(base_url=API_URL, timeout=10.0) as client:
        yield client

@pytest.mark.asyncio
async def test_get_visit_with_medications(api_client):
    """A visit with recorded medications returns all linked medications in the response"""
    # 1. Create a visit via API
    visit_payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. House",
        "specialty": "Diagnostics"
    }
    visit_res = await api_client.post("/visits/", json=visit_payload)
    assert visit_res.status_code == 201
    visit_id = visit_res.json()["id"]

    # 2. Add medications via API (Unit 1 functionality)
    meds = [
        {"drug": "Med A", "dose": "10mg", "frequency": "Once Daily", "start_date": date.today().isoformat()},
        {"drug": "Med B", "dose": "20mg", "frequency": "Twice Daily", "start_date": date.today().isoformat()}
    ]
    for med in meds:
        res = await api_client.post(f"/visits/{visit_id}/medications", json=med)
        assert res.status_code == 201

    # 3. Retrieve visit and assert the 'medications' field exists and contains the data
    get_res = await api_client.get(f"/visits/{visit_id}")
    assert get_res.status_code == 200
    data = get_res.json()
    
    assert "medications" in data
    assert len(data["medications"]) == 2
    
    med_names = [m["drug"] for m in data["medications"]]
    assert "Med A" in med_names
    assert "Med B" in med_names

@pytest.mark.asyncio
async def test_get_visit_no_medications(api_client):
    """A visit without any recorded medications returns an empty list in the medications field"""
    visit_payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. Strange"
    }
    visit_res = await api_client.post("/visits/", json=visit_payload)
    assert visit_res.status_code == 201
    visit_id = visit_res.json()["id"]

    get_res = await api_client.get(f"/visits/{visit_id}")
    assert get_res.status_code == 200
    data = get_res.json()
    
    assert "medications" in data
    assert data["medications"] == []

@pytest.mark.asyncio
async def test_get_nonexistent_visit_returns_404(api_client):
    """Retrieving a visit with a random UUID returns a 404 Not Found response"""
    random_id = str(uuid.uuid4())
    get_res = await api_client.get(f"/visits/{random_id}")
    assert get_res.status_code == 404
