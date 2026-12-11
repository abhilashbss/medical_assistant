import pytest
import httpx
import asyncio
from datetime import date
from api.visits.models import Base, Visit, engine, AsyncSessionLocal
from main import app
from fastapi import FastAPI

# We will use an async client for HTTP requests to a running server
# Since we cannot use a real browser here, we use httpx to call the API
# The server must be started by runctl-serve

@pytest.mark.asyncio
async def test_get_summary_success():
    """A logged-in user sees only their own visit summary."""
    # Use the environment variable for API URL provided by RunCtl
    import os
    api_url = os.environ.get("SEE_API_URL", "http://localhost:8000")
    
    # Setup data via a separate session (as we are testing the running app)
    # In a real scenario, we would use the API to seed data
    async with AsyncSessionLocal() as session:
        await session.execute(Visit.__table__.delete())
        visits = [
            Visit(user_id="User_Alpha", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="Cardiology", facility="F1", reason="R1", diagnosis="Diag1", notes="N1"),
            Visit(user_id="User_Alpha", visit_date=date(2023, 1, 2), doctor_name="D2", specialty="Cardiology", facility="F2", reason="R2", diagnosis="Diag2", notes="N2"),
            Visit(user_id="User_Alpha", visit_date=date(2023, 1, 3), doctor_name="D3", specialty="Cardiology", facility="F3", reason="R3", diagnosis="Diag3", notes="N3"),
            Visit(user_id="User_Alpha", visit_date=date(2023, 1, 4), doctor_name="D4", specialty="GP", facility="F4", reason="R4", diagnosis="Diag4", notes="N4"),
            Visit(user_id="User_Alpha", visit_date=date(2023, 1, 5), doctor_name="D5", specialty="GP", facility="F5", reason="R5", diagnosis="Diag5", notes="N5"),
            Visit(user_id="User_Beta", visit_date=date(2023, 1, 1), doctor_name="D6", specialty="Pediatrics", facility="F6", reason="R6", diagnosis="Diag6", notes="N6"),
            Visit(user_id="User_Beta", visit_date=date(2023, 1, 2), doctor_name="D7", specialty="Pediatrics", facility="F7", reason="R7", diagnosis="Diag7", notes="N7"),
        ]
        session.add_all(visits)
        await session.commit()

    async with httpx.AsyncClient() as client:
        response = await client.get(f"{api_url}/visits/summary", headers={"user_id": "User_Alpha"})
        assert response.status_code == 200
        data = response.json()
        assert data["total_count"] == 5
        assert data["counts_by_specialty"] == {"Cardiology": 3, "GP": 2}
        assert "Pediatrics" not in data["counts_by_specialty"]

@pytest.mark.asyncio
async def test_get_summary_unauthenticated():
    """An unauthenticated request is rejected."""
    import os
    api_url = os.environ.get("SEE_API_URL", "http://localhost:8000")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{api_url}/visits/summary")
        assert response.status_code == 401

@pytest.mark.asyncio
async def test_get_summary_no_visits():
    """A user with no visits receives a zeroed summary."""
    import os
    api_url = os.environ.get("SEE_API_URL", "http://localhost:8000")
    async with AsyncSessionLocal() as session:
        # Ensure User_Gamma has no visits
        await session.execute(Visit.__table__.delete())
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{api_url}/visits/summary", headers={"user_id": "User_Gamma"})
        assert response.status_code == 200
        data = response.json()
        assert data["total_count"] == 0
        assert data["counts_by_specialty"] == {}
