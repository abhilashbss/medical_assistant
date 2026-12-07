import os
from httpx import AsyncClient
import asyncio
from datetime import date, timedelta
import pytest

# Get API URL from environment or default
API_URL = os.getenv("SEE_API_URL", "http://127.0.0.1:8000")

@pytest.mark.asyncio
async def test_visit_lifecycle():
    """A user can create, read, update, and then delete a visit record."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        # User A
        headers = {"x-runctl-access": "authenticated", "user_id": "user_A"}
        
        # Create
        payload = {
            "visit_date": str(date.today()),
            "doctor_name": "Dr. Smith",
            "specialty": "General",
            "facility": "City Clinic",
            "reason": "Checkup",
            "diagnosis": "Healthy",
            "notes": "All good"
        }
        resp = await client.post("/visits/", json=payload, headers=headers)
        assert resp.status_code == 201
        visit_id = resp.json()["id"]
        
        # Read
        resp = await client.get("/visits/", headers=headers)
        assert resp.status_code == 200
        assert any(v["id"] == visit_id for v in resp.json())
        
        # Update
        update_payload = {"notes": "Updated notes"}
        resp = await client.put(f"/visits/{visit_id}", json=update_payload, headers=headers)
        assert resp.status_code == 200
        
        # Delete
        resp = await client.delete(f"/visits/{visit_id}", headers=headers)
        assert resp.status_code == 204


@pytest.mark.asyncio
async def test_visit_sorting():
    """Visits are returned in reverse chronological order."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        # Use a unique user for sorting test to avoid pollution
        user_id = f"user_sort_{asyncio.get_event_loop().time()}"
        headers = {"x-runctl-access": "authenticated", "user_id": user_id}
        
        dates = [
            str(date.today() - timedelta(days=10)),
            str(date.today() - timedelta(days=5)),
            str(date.today()),
        ]
        
        # Create visits in a random order to ensure sorting actually works
        import random
        shuffled_dates = dates[:]
        random.shuffle(shuffled_dates)
        
        for d in shuffled_dates:
            await client.post("/visits/", json={
                "visit_date": d,
                "doctor_name": f"Dr. {d}",
                "specialty": "S",
                "facility": "F",
                "reason": "R",
                "diagnosis": "D",
                "notes": "N"
            }, headers=headers)
        
        resp = await client.get("/visits/", headers=headers)
        assert resp.status_code == 200
        visits = resp.json()
        
        # Check reverse chronological order
        # visits[0] should be newest, visits[1] second newest, etc.
        # Sorting dates to ensure we know the expected order
        sorted_dates = sorted(dates, reverse=True)
        for i in range(len(sorted_dates)):
            assert visits[i]["visit_date"] == sorted_dates[i]

@pytest.mark.asyncio
async def test_ownership_isolation():
    """A user cannot access or modify a visit record owned by another user."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        # User A creates
        headers_a = {"x-runctl-access": "authenticated", "user_id": "user_A_iso"}
        payload = {
            "visit_date": str(date.today()),
            "doctor_name": "Dr. A",
            "specialty": "S",
            "facility": "F",
            "reason": "R",
            "diagnosis": "D",
            "notes": "N"
        }
        resp = await client.post("/visits/", json=payload, headers=headers_a)
        visit_id = resp.json()["id"]
        
        # User B tries to access
        headers_b = {"x-runctl-access": "authenticated", "user_id": "user_B_iso"}
        
        # GET
        resp = await client.get(f"/visits/{visit_id}", headers=headers_b)
        assert resp.status_code == 404
        
        # PUT
        resp = await client.put(f"/visits/{visit_id}", json={"notes": "hack"}, headers=headers_b)
        assert resp.status_code == 404
        
        # DELETE
        resp = await client.delete(f"/visits/{visit_id}", headers=headers_b)
        assert resp.status_code == 404

@pytest.mark.asyncio
async def test_future_date_rejection():
    """Creating a visit with a future date is rejected."""
    async with AsyncClient(base_url=API_URL, follow_redirects=True) as client:
        headers = {"x-runctl-access": "authenticated", "user_id": "user_future"}
        payload = {
            "visit_date": str(date.today() + timedelta(days=1)),
            "doctor_name": "Dr. Future",
            "specialty": "S",
            "facility": "F",
            "reason": "R",
            "diagnosis": "D",
            "notes": "N"
        }
        resp = await client.post("/visits/", json=payload, headers=headers)
        assert resp.status_code == 422
