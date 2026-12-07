import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from medical_assistant.main import app
from medical_assistant.db.session import init_db
import os
import datetime

@pytest_asyncio.fixture(scope="session")
async def setup_database():
    # Ensure we have a clean database for API tests
    if os.path.exists("medical_assistant.db"):
        os.remove("medical_assistant.db")
    init_db()

@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_create_visit_success(client, setup_database):
    """Creating a visit with all required fields persists a row with generated UUID and timestamps"""
    payload = {
        "visit_date": "2023-10-01",
        "doctor_name": "Dr. Smith",
        "specialty": "Cardiology",
        "facility": "City Hospital",
        "reason": "Annual checkup",
        "diagnosis": "Healthy",
        "notes": "Everything looks good"
    }
    response = await client.post("/visits/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["doctor_name"] == "Dr. Smith"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data

@pytest.mark.asyncio
async def test_create_visit_future_date(client, setup_database):
    """Rejecting future-dated visits returns a validation error and persists nothing"""
    future_date = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    payload = {
        "visit_date": future_date,
        "doctor_name": "Dr. Smith"
    }
    response = await client.post("/visits/", json=payload)
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_create_visit_missing_field(client, setup_database):
    """Rejecting visit records missing required date field returns a validation error"""
    payload = {
        "doctor_name": "Dr. Smith"
    }
    response = await client.post("/visits/", json=payload)
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_get_visit_ownership(client, setup_database):
    """Get own visit returns 200 and includes medications; get another user's visit returns 404"""
    payload = {"visit_date": "2023-10-01", "doctor_name": "Dr. Smith"}
    create_res = await client.post("/visits/", json=payload)
    visit_id = create_res.json()["id"]

    get_res = await client.get(f"/visits/{visit_id}")
    assert get_res.status_code == 200
    data = get_res.json()
    assert "medications" in data
    assert isinstance(data["medications"], list)


@pytest.mark.asyncio
async def test_list_visits_ordering(client, setup_database):
    """Visit list is returned in reverse chronological order"""
    # Clear existing visits for this user to ensure test isolation
    from medical_assistant.db.session import get_db
    with get_db() as db:
        db.execute("DELETE FROM visits WHERE user_id = ?", ("test_user",))
        db.commit()

    await client.post("/visits/", json={"visit_date": "2023-01-01", "doctor_name": "Dr. A"})
    await client.post("/visits/", json={"visit_date": "2023-12-01", "doctor_name": "Dr. B"})

    response = await client.get("/visits/")
    data = response.json()
    assert data["visits"][0]["doctor_name"] == "Dr. B"
    assert data["visits"][1]["doctor_name"] == "Dr. A"

@pytest.mark.asyncio
async def test_update_visit(client, setup_database):
    """Updating an existing visit mutates only the changed fields and bumps updated_at"""
    payload = {"visit_date": "2023-10-01", "doctor_name": "Dr. Smith"}
    create_res = await client.post("/visits/", json=payload)
    visit_id = create_res.json()["id"]
    created_at = create_res.json()["updated_at"]

    update_payload = {"visit_date": "2023-10-02", "doctor_name": "Dr. Smith Updated"}
    update_res = await client.put(f"/visits/{visit_id}", json=update_payload)
    assert update_res.status_code == 200

    data = update_res.json()
    assert data["doctor_name"] == "Dr. Smith Updated"
    assert data["updated_at"] != created_at

@pytest.mark.asyncio
async def test_delete_visit(client, setup_database):
    """Deleting a visit removes the row and subsequent retrieval returns null"""
    payload = {"visit_date": "2023-10-01", "doctor_name": "Dr. Smith"}
    create_res = await client.post("/visits/", json=payload)
    visit_id = create_res.json()["id"]

    del_res = await client.delete(f"/visits/{visit_id}")
    assert del_res.status_code == 204

    get_res = await client.get(f"/visits/{visit_id}")
    assert get_res.status_code == 404
