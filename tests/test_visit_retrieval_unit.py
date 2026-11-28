import pytest
import pytest_asyncio
from httpx import AsyncClient
from medical_assistant.main import app
import uuid
from datetime import date, timedelta

@pytest_asyncio.fixture
async def client():
    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_u2_c3_returns_404_for_non_existent_visit(client):
    # AC3: Given a visit ID that does not exist, attempting to record a medication returns a 404 Not Found error.
    # Note: The unit contract also says GET /visits/{visitId} returns 404 Not Found when the visitId does not exist.
    visit_id = str(uuid.uuid4())
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_u2_c4_returns_empty_medications_for_visit_without_meds(client):
    # U2.C4: Returns 200 OK with empty medications array for visits without medications
    payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. Empty",
        "specialty": "General",
        "facility": "Clinic A",
        "reason": "Checkup",
        "diagnosis": "None",
        "notes": "No meds"
    }
    create_res = await client.post("/visits/", json=payload)
    assert create_res.status_code == 201
    visit_id = create_res.json()["id"]
    
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 200
    data = response.json()
    assert "medications" in data
    assert data["medications"] == []

@pytest.mark.asyncio
async def test_u2_c2_medication_objects_contain_specified_fields(client):
    # U2.C2: Response contains Medication objects with drug, dose, frequency, start_date, and optional end_date
    payload = {
        "visit_date": date.today().isoformat(),
        "doctor_name": "Dr. Meds",
    }
    create_res = await client.post("/visits/", json=payload)
    assert create_res.status_code == 201
    visit_id = create_res.json()["id"]
    
    # 1. Med with only required fields
    med1_payload = {
        "drug": "Aspirin",
        "dose": "100mg",
        "frequency": "Once daily",
        "start_date": date.today().isoformat()
    }
    res1 = await client.post(f"/visits/{visit_id}/medications", json=med1_payload)
    assert res1.status_code == 201
    
    # 2. Med with optional end_date
    end_date = (date.today() + timedelta(days=7)).isoformat()
    med2_payload = {
        "drug": "Amoxicillin",
        "dose": "500mg",
        "frequency": "Thrice daily",
        "start_date": date.today().isoformat(),
        "end_date": end_date
    }
    res2 = await client.post(f"/visits/{visit_id}/medications", json=med2_payload)
    assert res2.status_code == 201
    
    # Retrieve visit
    response = await client.get(f"/visits/{visit_id}")
    assert response.status_code == 200
    meds = response.json()["medications"]
    assert len(meds) == 2
    
    # Verify fields for both
    for med in meds:
        assert "id" in med
        assert "drug" in med
        assert "dose" in med
        assert "frequency" in med
        assert "start_date" in med
        
    # Verify end_date specifically
    med_with_end = next(m for m in meds if m["drug"] == "Amoxicillin")
    assert med_with_end["end_date"] == end_date
    
    med_without_end = next(m for m in meds if m["drug"] == "Aspirin")
    assert "end_date" not in med_without_end or med_without_end["end_date"] is None
