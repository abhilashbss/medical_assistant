import os
from httpx import AsyncClient
import asyncio
from datetime import date
import pytest

# Get API URL from environment or default
API_URL = os.getenv("SEE_API_URL", "http://127.0.0.1:8000")

@pytest.mark.asyncio
async def test_link_and_retrieve_flow():
    """A user who links a medication to a visit can see it in the visit's medication list."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_a = "user_flow_a"
        headers = {"x-runctl-access": "authenticated", "user_id": user_a}
        
        # 1. Create Visit
        visit_payload = {
            "visit_date": str(date.today()),
            "doctor_name": "Dr. A",
            "specialty": "General",
            "facility": "Clinic A",
            "reason": "Checkup",
            "diagnosis": "Healthy",
            "notes": "None"
        }
        v_resp = await client.post("/visits/", json=visit_payload, headers=headers)
        assert v_resp.status_code == 201
        visit_id = v_resp.json()["id"]
        
        # 2. Create Medication
        m_payload = {"name": "Med A"}
        m_resp = await client.post("/medications/", json=m_payload, headers=headers)
        assert m_resp.status_code == 201
        med_id = m_resp.json()["id"]

        
        # 3. Link Medication to Visit
        link_resp = await client.post(f"/visits/{visit_id}/medications?medication_id={med_id}", headers=headers)
        assert link_resp.status_code == 201
        
        # 4. Retrieve and Verify
        get_resp = await client.get(f"/visits/{visit_id}/medications", headers=headers)
        assert get_resp.status_code == 200
        assert any(m["id"] == med_id for m in get_resp.json())

@pytest.mark.asyncio
async def test_cross_user_linkage_denied():
    """A user who attempts to link another user's medication receives a 404."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_a = "user_iso_a"
        user_b = "user_iso_b"
        headers_a = {"x-runctl-access": "authenticated", "user_id": user_a}
        headers_b = {"x-runctl-access": "authenticated", "user_id": user_b}
        
        # User A creates visit
        v_payload = {
            "visit_date": str(date.today()),
            "doctor_name": "Dr. A",
            "specialty": "S",
            "facility": "F",
            "reason": "R",
            "diagnosis": "D",
            "notes": "N"
        }
        v_resp = await client.post("/visits/", json=v_payload, headers=headers_a)
        visit_id = v_resp.json()["id"]
        
        # User B creates medication
        m_payload = {"name": "Med B"}
        m_resp = await client.post("/medications/", json=m_payload, headers=headers_b)
        assert m_resp.status_code == 201
        med_id = m_resp.json()["id"]
        
        # User A tries to link User B's med to User A's visit -> 404
        link_resp = await client.post(f"/visits/{visit_id}/medications?medication_id={med_id}", headers=headers_a)
        assert link_resp.status_code == 404

@pytest.mark.asyncio
async def test_link_deletion():
    """A user who removes a linked medication no longer sees it in the list."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        user_a = "user_del_a"
        headers = {"x-runctl-access": "authenticated", "user_id": user_a}
        
        # Create resources
        v_resp = await client.post("/visits/", json={
            "visit_date": str(date.today()),
            "doctor_name": "Dr. A",
            "specialty": "S",
            "facility": "F",
            "reason": "R",
            "diagnosis": "D",
            "notes": "N"
        }, headers=headers)
        visit_id = v_resp.json()["id"]
        
        m_resp = await client.post("/medications/", json={"name": "Med A"}, headers=headers)
        assert m_resp.status_code == 201
        med_id = m_resp.json()["id"]
        
        # Link
        await client.post(f"/visits/{visit_id}/medications?medication_id={med_id}", headers=headers)
        
        # Delete
        del_resp = await client.delete(f"/visits/{visit_id}/medications/{med_id}", headers=headers)
        assert del_resp.status_code == 204
        
        # Verify
        get_resp = await client.get(f"/visits/{visit_id}/medications", headers=headers)
        assert get_resp.status_code == 200
        assert not any(m["id"] == med_id for m in get_resp.json())
