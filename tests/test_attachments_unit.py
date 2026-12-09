from datetime import date
import os
import pytest
import uuid
from fastapi.testclient import TestClient
from api.visits.models import Base, AsyncSessionLocal, init_db, Visit, VisitAttachment
from main import app
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import shutil
import tempfile

# Mocking the UPLOAD_DIR for unit tests
TEMP_UPLOAD_DIR = tempfile.mkdtemp()
os.environ["UPLOAD_DIR"] = TEMP_UPLOAD_DIR

@pytest.fixture(scope="function", autouse=True)
async def setup_db():
    # Use a fresh database for each test
    await init_db()
    yield

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
async def db_session():
    async with AsyncSessionLocal() as session:
        yield session

@pytest.mark.asyncio
async def test_upload_file_too_large(client, db_session):
    # Setup: Create a visit
    user_id = "user1"
    visit = Visit(user_id=user_id, visit_date=date(2023, 1, 1), doctor_name="Dr. Smith", specialty="GP", facility="Clinic", reason="Checkup", diagnosis="None")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    # Create a file larger than 10MB
    large_content = b"a" * (11 * 1024 * 1024)
    files = {"file": ("large.pdf", large_content, "application/pdf")}
    
    response = client.post(f"/visits/{visit_id}/attachments/", headers={"user_id": user_id}, files=files)
    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]

@pytest.mark.asyncio
async def test_upload_invalid_mime_type(client, db_session):
    # Setup: Create a visit
    user_id = "user1"
    visit = Visit(user_id=user_id, visit_date=date(2023, 1, 1), doctor_name="Dr. Smith", specialty="GP", facility="Clinic", reason="Checkup", diagnosis="None")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    # Invalid mime type
    content = b"some content"
    files = {"file": ("test.exe", content, "application/x-msdownload")}
    
    response = client.post(f"/visits/{visit_id}/attachments/", headers={"user_id": user_id}, files=files)
    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]

@pytest.mark.asyncio
async def test_upload_valid_file(client, db_session):
    # Setup: Create a visit
    user_id = "user1"
    visit = Visit(user_id=user_id, visit_date=date(2023, 1, 1), doctor_name="Dr. Smith", specialty="GP", facility="Clinic", reason="Checkup", diagnosis="None")
    db_session.add(visit)
    await db_session.commit()
    visit_id = visit.id

    # Valid PDF
    content = b"PDF content"
    files = {"file": ("test.pdf", content, "application/pdf")}
    
    response = client.post(f"/visits/{visit_id}/attachments/", headers={"user_id": user_id}, files=files)
    assert response.status_code == 201
    
    data = response.json()
    assert data["filename"] == "test.pdf"
    assert data["content_type"] == "application/pdf"
    
    # Verify DB record
    result = await db_session.execute(select(VisitAttachment).where(VisitAttachment.id == data["id"]))
    attachment = result.scalar_one_or_none()
    assert attachment is not None
    assert attachment.filename == "test.pdf"
    
    # Verify file exists on disk
    assert os.path.exists(attachment.storage_path)

@pytest.mark.asyncio
async def test_delete_attachment(client, db_session):
    # Setup: Create visit and attachment
    user_id = "user1"
    visit = Visit(user_id=user_id, visit_date=date(2023, 1, 1), doctor_name="Dr. Smith", specialty="GP", facility="Clinic", reason="Checkup", diagnosis="None")
    db_session.add(visit)
    await db_session.commit()
    
    content = b"PDF content"
    files = {"file": ("test.pdf", content, "application/pdf")}
    resp = client.post(f"/visits/{visit.id}/attachments/", headers={"user_id": user_id}, files=files)
    attachment_id = resp.json()["id"]
    storage_path = resp.json()["storage_path"]

    # Delete
    response = client.delete(f"/attachments/{attachment_id}", headers={"user_id": user_id})
    assert response.status_code == 204
    
    # Verify DB record gone
    result = await db_session.execute(select(VisitAttachment).where(VisitAttachment.id == attachment_id))
    assert result.scalar_one_or_none() is None
    
    # Verify file gone
    assert not os.path.exists(storage_path)
