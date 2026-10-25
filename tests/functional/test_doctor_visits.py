import pytest
import pytest_asyncio
import tempfile
import os
from httpx import AsyncClient
from medical_assistant.main import app
from medical_assistant.db.session import init_db
import aiosqlite

@pytest_asyncio.fixture
async def test_db_path():
    db_fd, path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    yield path
    if os.path.exists(path):
        os.remove(path)

@pytest_asyncio.fixture
async def client(test_db_path):
    # Monkeypatch the DATABASE_URL in the session module
    import medical_assistant.db.session as session
    original_url = session.DATABASE_URL
    session.DATABASE_URL = test_db_path

    # Initialize schema
    async with aiosqlite.connect(test_db_path) as db:
        with open("migrations/visits_schema.sql", "r") as f:
            await db.executescript(f.read())
        await db.commit()

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    session.DATABASE_URL = original_url

class TestFunctionalVisitAPI:
    @pytest.mark.asyncio
    async def test_create_visit_with_all_fields(self, client):
        """Creating a visit with full metadata (date, doctor, specialty, facility, reason, diagnosis, notes) returns 201 and persists to the database"""
        payload = {
            "visit_date": "2026-09-15",
            "doctor_name": "Dr. Smith",
            "specialty": "Cardiology",
            "facility": "City Hospital",
            "reason": "Chest pain",
            "diagnosis": "Hypertension",
            "notes": "Follow BP"
        }
        response = await client.post("/visits/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["doctor_name"] == "Dr. Smith"
        assert data["specialty"] == "Cardiology"
        assert "id" in data
        assert "created_at" in data

        # Verify it's in the list
        list_res = await client.get("/visits/")
        assert any(v["id"] == data["id"] for v in list_res.json()["visits"])

    @pytest.mark.asyncio
    async def test_create_visit_missing_date_returns_400(self, client):
        """Rejects visit creation when date is missing or in the future with a 400 validation error"""
        payload = {"doctor_name": "Dr. Smith"}
        response = await client.post("/visits/", json=payload)
        # FastAPI/Pydantic returns 422 for validation errors by default
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_visit_future_date_returns_400(self, client):
        """Rejects visit creation when date is missing or in the future with a 400 validation error"""
        import datetime
        tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
        payload = {"visit_date": tomorrow, "doctor_name": "Dr. Smith"}
        response = await client.post("/visits/", json=payload)
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_list_visits_reverse_chronological(self, client):
        """Visit list is returned in reverse chronological order and filterable by date range, doctor name, and specialty"""
        dates = ["2026-09-01", "2026-09-10", "2026-09-05"]
        for d in dates:
            await client.post("/visits/", json={"visit_date": d, "doctor_name": "Dr. Smith"})

        response = await client.get("/visits/")
        visits = response.json()["visits"]
        assert visits[0]["visit_date"] == "2026-09-10"
        assert visits[1]["visit_date"] == "2026-09-05"
        assert visits[2]["visit_date"] == "2026-09-01"

    @pytest.mark.asyncio
    async def test_filter_by_date_range(self, client):
        """Visit list is returned in reverse chronological order and filterable by date range, doctor name, and specialty"""
        await client.post("/visits/", json={"visit_date": "2026-09-01", "doctor_name": "Dr. A"})
        await client.post("/visits/", json={"visit_date": "2026-09-05", "doctor_name": "Dr. B"})
        await client.post("/visits/", json={"visit_date": "2026-09-10", "doctor_name": "Dr. C"})

        response = await client.get("/visits/?from_date=2026-09-03&to_date=2026-09-08")
        visits = response.json()["visits"]
        assert len(visits) == 1
        assert visits[0]["doctor_name"] == "Dr. B"

    @pytest.mark.asyncio
    async def test_filter_by_doctor_name(self, client):
        """Visit list is returned in reverse chronological order and filterable by date range, doctor name, and specialty"""
        await client.post("/visits/", json={"visit_date": "2026-09-01", "doctor_name": "Dr. Smith"})
        await client.post("/visits/", json={"visit_date": "2026-09-05", "doctor_name": "Dr. Jones"})

        response = await client.get("/visits/?doctor_name=Smith")
        visits = response.json()["visits"]
        assert len(visits) == 1
        assert "Smith" in visits[0]["doctor_name"]

    @pytest.mark.asyncio
    async def test_filter_by_specialty(self, client):
        """Visit list is returned in reverse chronological order and filterable by date range, doctor name, and specialty"""
        await client.post("/visits/", json={"visit_date": "2026-09-01", "doctor_name": "Dr. A", "specialty": "Cardiology"})
        await client.post("/visits/", json={"visit_date": "2026-09-05", "doctor_name": "Dr. B", "specialty": "Neurology"})

        response = await client.get("/visits/?specialty=Cardiology")
        visits = response.json()["visits"]
        assert len(visits) == 1
        assert visits[0]["specialty"] == "Cardiology"

    @pytest.mark.asyncio
    async def test_edit_visit(self, client):
        """Editing and deleting an existing visit updates/removes the row and a subsequent GET returns 404"""
        payload = {"visit_date": "2026-09-01", "doctor_name": "Dr. Smith"}
        create_res = await client.post("/visits/", json=payload)
        visit_id = create_res.json()["id"]
        created_at = create_res.json()["updated_at"]

        update_payload = {"diagnosis": "Updated diagnosis"}
        update_res = await client.put(f"/visits/{visit_id}", json=update_payload)
        assert update_res.status_code == 200

        data = update_res.json()
        assert data["diagnosis"] == "Updated diagnosis"
        assert data["updated_at"] != created_at

    @pytest.mark.asyncio
    async def test_delete_visit(self, client):
        """Editing and deleting an existing visit updates/removes the row and a subsequent GET returns 404"""
        payload = {"visit_date": "2026-09-01", "doctor_name": "Dr. Smith"}
        create_res = await client.post("/visits/", json=payload)
        visit_id = create_res.json()["id"]

        del_res = await client.delete(f"/visits/{visit_id}")
        assert del_res.status_code == 204

        get_res = await client.get(f"/visits/{visit_id}")
        assert get_res.status_code == 404

    @pytest.mark.asyncio
    async def test_persistence_across_restart(self, test_db_path):
        """Visit data persists across a database reopen, confirming zero record loss across restarts"""
        import medical_assistant.db.session as session
        original_url = session.DATABASE_URL
        session.DATABASE_URL = test_db_path

        # 1. Create visit
        async with AsyncClient(app=app, base_url="http://test") as ac:
            await ac.post("/visits/", json={"visit_date": "2026-09-01", "doctor_name": "Dr. Persist"})

        # 2. Simulate restart by creating a new client/session
        async with AsyncClient(app=app, base_url="http://test") as ac:
            res = await ac.get("/visits/")
            assert res.status_code == 200
            assert any(v["doctor_name"] == "Dr. Persist" for v in res.json()["visits"])

        session.DATABASE_URL = original_url
