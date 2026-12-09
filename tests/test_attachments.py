import os
import pytest
import asyncio
from datetime import date
from fastapi.testclient import TestClient
from main import app
from api.visits.models import init_db, Visit, VisitAttachment, AsyncSessionLocal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    # Initialize DB tables
    asyncio.run(init_db())
    yield

@pytest.fixture
async def db_session():
    async with AsyncSessionLocal() as session:
        yield session

@pytest.mark.asyncio
async def test_upload_size_validation(db_session):
    """Uploads exceeding 10MB should return 400."""
    # Create a visit first
    visit = Visit(user_id="user_1", visit_date=date(2023, 1, 1), doctor_name="D", specialty="S", facility="F", reason="R", diagnosis="D", notes="N")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    # 11MB file
    large_content = b"0" * (11 * 1024 * 1024)
    files = {"file": ("large.pdf", large_content, "application/pdf")}
    headers = {"user_id": "user_1"}
    
    response = client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers)
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_upload_type_validation(db_session):
    """Uploads of forbidden types (.exe) should return 400."""
    visit = Visit(user_id="user_1", visit_date=date(2023, 1, 1), doctor_name="D", specialty="S", facility="F", reason="R", diagnosis="D", notes="N")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    content = b"some binary content"
    files = {"file": ("malicious.exe", content, "application/x-msdownload")}
    headers = {"user_id": "user_1"}
    
    response = client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers)
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_persistence_and_ownership(db_session):
    """DB record should store correct visit_id and user_id."""
    visit = Visit(user_id="user_1", visit_date=date(2023, 1, 1), doctor_name="D", specialty="S", facility="F", reason="R", diagnosis="D", notes="N")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    content = b"test report"
    files = {"file": ("report.pdf", content, "application/pdf")}
    headers = {"user_id": "user_1"}
    
    response = client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["visit_id"] == visit_id
    assert data["user_id"] == "user_1"

@pytest.mark.asyncio
async def test_isolation_incorrect_user(db_session):
    """Users cannot access attachments for visits they do not own."""
    # User 1 owns visit and attachment
    visit = Visit(user_id="user_1", visit_date=date(2023, 1, 1), doctor_name="D", specialty="S", facility="F", reason="R", diagnosis="D", notes="N")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id
    
    content = b"secret"
    files = {"file": ("secret.pdf", content, "application/pdf")}
    headers_1 = {"user_id": "user_1"}
    up_resp = client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers_1)
    attachment_id = up_resp.json()["id"]
    
    # User 2 tries to access
    headers_2 = {"user_id": "user_2"}
    response = client.get(f"/attachments/{attachment_id}", headers=headers_2)
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_physical_file_deletion(db_session):
    """DELETE removes both the DB record and the physical file."""
    visit = Visit(user_id="user_1", visit_date=date(2023, 1, 1), doctor_name="D", specialty="S", facility="F", reason="R", diagnosis="D", notes="N")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    content = b"delete me"
    files = {"file": ("delete.pdf", content, "application/pdf")}
    headers = {"user_id": "user_1"}
    up_resp = client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers)
    attachment = up_resp.json()
    attachment_id = attachment["id"]
    storage_path = attachment["storage_path"]
    
    assert os.path.exists(storage_path)
    
    response = client.delete(f"/attachments/{attachment_id}", headers=headers)
    assert response.status_code == 204
    
    # Verify file is gone
    assert not os.path.exists(storage_path)
    
    # Verify DB record is gone
    result = await db_session.execute(select(VisitAttachment).where(VisitAttachment.id == attachment_id))
    assert result.scalar_one_or_none() is None
