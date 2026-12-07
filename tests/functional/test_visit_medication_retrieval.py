import pytest
import pytest_asyncio
from httpx import AsyncClient
import os
import uuid
from datetime import date

@pytest_asyncio.fixture
async def client():
    # Use 127.0.0.1 to avoid hostname resolution issues in some environments
    api_url = os.environ.get("SEE_API_URL", "http://127.0.0.1:8000")
    async with AsyncClient(base_url=api_url) as ac:
        yield ac

@pytest.mark.asyncio
async def test_u2_c1_get_visit_returns_visit_and_linked_medications(client):
    """A visit with recorded medications returns the visit and all medications in a single API call"""
    # 1. Create a visit


    visit_payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. Linked",
        "specialty": "Neurology",
        "facility": "Neuro Center",
        "reason": "Headache",
        "diagnosis": "Migraine",
        "notes": "Prescribed medication"
    }
    create_res = await client.post("/visits/", json=visit_payload)
    assert create_res.status_code == 201
    visit_id = create_res.json()["id"]
    
    # 2. Record multiple medications
    meds_to_record = [
        {"drug": "Sumatriptan", "dose": "50mg", "frequency": "As needed", "start_date": date.today().isoformat()},
        {"drug": "Propranolol", "dose": "20mg", "frequency": "Twice daily", "start_date": date.today().isoformat()}
    ]
    
    for med_data in meds_to_record:
        med_res = await client.post(f"/visits/{visit_id}/medications", json=med_data)
        assert med_res.status_code == 201

    # 3. Retrieve visit and verify medications
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 200
    data = response.json()
    
    assert data["doctor_name"] == "Dr. Linked"
    assert "medications" in data
    assert len(data["medications"]) == 2
    
    drugs = [m["drug"] for m in data["medications"]]
    assert "Sumatriptan" in drugs
    assert "Propranolol" in drugs

@pytest.mark.asyncio
async def test_u2_c4_get_visit_returns_empty_meds_array_when_no_meds(client):
    """A visit without medications returns the visit and an empty medication list"""
    # U2.C4: Returns 200 OK with empty medications array for visits without medications


    visit_payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. Empty",
    }
    create_res = await client.post("/visits/", json=visit_payload)
    assert create_res.status_code == 201
    visit_id = create_res.json()["id"]
    
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["medications"] == []

@pytest.mark.asyncio
async def test_u2_c3_get_visit_returns_404_for_non_existent_visit(client):
    """Invalid visit IDs result in 404 Not Found"""
    # U2.C3: Returns 404 Not Found for non-existent visitId


    visit_id = str(uuid.uuid4())
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 404
