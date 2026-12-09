import os
import pytest
from httpx import AsyncClient
from datetime import date
import shutil

API_URL = os.getenv("SEE_API_URL", "http://127.0.0.1:8000")
# Use a directory relative to the test file within the repository
TEST_UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "test_uploads")

@pytest.fixture(scope="session", autouse=True)
def setup_upload_dir():
    if os.path.exists(TEST_UPLOAD_DIR):
        shutil.rmtree(TEST_UPLOAD_DIR)
    os.makedirs(TEST_UPLOAD_DIR)
    yield
    shutil.rmtree(TEST_UPLOAD_DIR)

def create_sample_file(path, content=b"sample content", ext=".pdf"):
    with open(path, "wb") as f:
        f.write(content)
    return path

@pytest.mark.asyncio
async def test_upload_download_flow():
    """A user can upload and then download a lab report for their own visit."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_id = "user_flow_1"
        headers = {"x-runctl-access": "authenticated", "user_id": user_id}
        
        # 1. Create a visit first
        visit_payload = {
            "visit_date": str(date.today()),
            "doctor_name": "Dr. Lab",
            "specialty": "Pathology",
            "facility": "LabCorp",
            "reason": "Blood Test",
            "diagnosis": "Normal",
            "notes": "Routine"
        }
        v_resp = await client.post("/visits/", json=visit_payload, headers=headers)
        visit_id = v_resp.json()["id"]
        
        # 2. Upload attachment
        file_content = b"PDF-CONTENT-LAB-REPORT"
        files = {"file": ("lab_report.pdf", file_content, "application/pdf")}
        up_resp = await client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers)
        assert up_resp.status_code == 201
        attachment_id = up_resp.json()["id"]
        
        # 3. Download attachment
        dl_resp = await client.get(f"/attachments/{attachment_id}", headers=headers)
        assert dl_resp.status_code == 200
        assert dl_resp.content == file_content

@pytest.mark.asyncio
async def test_cross_user_access_blocked():
    """A user is blocked from accessing documents of another user's visit."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        # User A creates visit and attachment
        headers_a = {"x-runctl-access": "authenticated", "user_id": "user_a_blocked"}
        v_resp = await client.post("/visits/", json={
            "visit_date": str(date.today()), "doctor_name": "Dr. A", "specialty": "S", 
            "facility": "F", "reason": "R", "diagnosis": "D", "notes": "N"
        }, headers=headers_a)
        visit_id = v_resp.json()["id"]
        
        files = {"file": ("secret.pdf", b"secret", "application/pdf")}
        up_resp = await client.post(f"/visits/{visit_id}/attachments/", files=files, headers=headers_a)
        attachment_id = up_resp.json()["id"]
        
        # User B tries to access
        headers_b = {"x-runctl-access": "authenticated", "user_id": "user_b_blocked"}
        dl_resp = await client.get(f"/attachments/{attachment_id}", headers=headers_b)
        assert dl_resp.status_code == 404

@pytest.mark.asyncio
async def test_list_attachments_for_visit():
    """A user can list all attachments for a specific visit."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_id = "user_list_1"
        headers = {"x-runctl-access": "authenticated", "user_id": user_id}
        
        v_resp = await client.post("/visits/", json={
            "visit_date": str(date.today()), "doctor_name": "Dr. L", "specialty": "S", 
            "facility": "F", "reason": "R", "diagnosis": "D", "notes": "N"
        }, headers=headers)
        visit_id = v_resp.json()["id"]
        
        # Upload 2 files
        await client.post(f"/visits/{visit_id}/attachments/", files={"file": ("f1.pdf", b"1", "application/pdf")}, headers=headers)
        await client.post(f"/visits/{visit_id}/attachments/", files={"file": ("f2.png", b"2", "image/png")}, headers=headers)
        
        list_resp = await client.get(f"/visits/{visit_id}/attachments/", headers=headers)
        assert list_resp.status_code == 200
        attachments = list_resp.json()
        assert len(attachments) == 2
        filenames = [a["filename"] for a in attachments]
        assert "f1.pdf" in filenames
        assert "f2.png" in filenames

@pytest.mark.asyncio
async def test_deleted_attachment_not_retrievable():
    """A deleted attachment is no longer retrievable."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_id = "user_del_1"
        headers = {"x-runctl-access": "authenticated", "user_id": user_id}
        
        v_resp = await client.post("/visits/", json={
            "visit_date": str(date.today()), "doctor_name": "Dr. D", "specialty": "S", 
            "facility": "F", "reason": "R", "diagnosis": "D", "notes": "N"
        }, headers=headers)
        visit_id = v_resp.json()["id"]
        
        up_resp = await client.post(f"/visits/{visit_id}/attachments/", files={"file": ("del.txt", b"del", "text/plain")}, headers=headers)
        attachment_id = up_resp.json()["id"]
        
        # Delete
        del_resp = await client.delete(f"/attachments/{attachment_id}", headers=headers)
        assert del_resp.status_code == 204
        
        # Try to get
        get_resp = await client.get(f"/attachments/{attachment_id}", headers=headers)
        assert get_resp.status_code == 404
