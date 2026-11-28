import pytest
import pytest_asyncio
from datetime import date, datetime, timedelta
from pydantic import ValidationError
from medical_assistant.api.visits.models import VisitCreate
from medical_assistant.db.repository import VisitRepository

@pytest.mark.asyncio
async def test_create_visit_valid(repository):
    visit_data = VisitCreate(
        visit_date=date.today(),
        doctor_name="Dr. House",
        specialty="Diagnostics",
        facility="Princeton-Plainsboro",
        reason="Lupus?",
        diagnosis="Not Lupus",
        notes="Test notes"
    )
    user_id = "user_123"
    saved = await repository.create(user_id, visit_data)

    assert saved["id"] is not None
    assert saved["user_id"] == user_id
    assert saved["doctor_name"] == "Dr. House"
    assert "created_at" in saved
    assert "updated_at" in saved

@pytest.mark.asyncio
async def test_create_visit_missing_date(repository):
    # Pydantic will catch this before it reaches the repository
    with pytest.raises(ValidationError):
        VisitCreate(doctor_name="Dr. House")

@pytest.mark.asyncio
async def test_create_visit_future_date(repository):
    future_date = date.today() + timedelta(days=1)
    with pytest.raises(ValidationError, match="Visit date cannot be in the future"):
        VisitCreate(visit_date=future_date, doctor_name="Dr. House")

@pytest.mark.asyncio
async def test_create_visit_empty_doctor_name(repository):
    with pytest.raises(ValidationError):
        VisitCreate(visit_date=date.today(), doctor_name="")

@pytest.mark.asyncio
async def test_get_visit_by_id(repository):
    visit_data = VisitCreate(visit_date=date.today(), doctor_name="Dr. Smith")
    user_id = "user_123"
    saved = await repository.create(user_id, visit_data)

    retrieved = await repository.get_by_id(saved["id"], user_id)
    assert retrieved is not None
    assert retrieved["doctor_name"] == "Dr. Smith"

@pytest.mark.asyncio
async def test_get_visit_wrong_user(repository):
    visit_data = VisitCreate(visit_date=date.today(), doctor_name="Dr. Smith")
    user_id = "user_123"
    saved = await repository.create(user_id, visit_data)

    retrieved = await repository.get_by_id(saved["id"], "wrong_user")
    assert retrieved is None

@pytest.mark.asyncio
async def test_update_visit(repository):
    visit_data = VisitCreate(visit_date=date.today(), doctor_name="Dr. Smith")
    user_id = "user_123"
    saved = await repository.create(user_id, visit_data)

    # Wait a moment to ensure updated_at will be different
    import asyncio
    await asyncio.sleep(0.1)

    update_data = {"doctor_name": "Dr. Smith Updated", "specialty": "Neurology"}
    updated = await repository.update(saved["id"], user_id, update_data)

    assert updated["doctor_name"] == "Dr. Smith Updated"
    assert updated["specialty"] == "Neurology"
    assert updated["updated_at"] > saved["updated_at"]

@pytest.mark.asyncio
async def test_delete_visit(repository):
    visit_data = VisitCreate(visit_date=date.today(), doctor_name="Dr. Smith")
    user_id = "user_123"
    saved = await repository.create(user_id, visit_data)

    success = await repository.delete(saved["id"], user_id)
    assert success is True

    retrieved = await repository.get_by_id(saved["id"], user_id)
    assert retrieved is None

@pytest.mark.asyncio
async def test_list_visits_ordering(repository):
    user_id = "user_123"
    dates = [date.today() - timedelta(days=i) for i in range(3)] # Today, Yesterday, 2 days ago
    for d in dates:
        await repository.create(user_id, VisitCreate(visit_date=d, doctor_name="Dr. Smith"))

    result = await repository.list_visits(user_id)
    visits = result["visits"]

    assert len(visits) == 3
    # Most recent first
    assert visits[0]["visit_date"] >= visits[1]["visit_date"]
    assert visits[1]["visit_date"] >= visits[2]["visit_date"]

@pytest.mark.asyncio
async def test_get_visit_with_medications(repository, db):
    # Create a visit
    visit_data = VisitCreate(visit_date=date.today(), doctor_name="Dr. Smith")
    user_id = "user_123"
    saved_visit = await repository.create(user_id, visit_data)
    visit_id = saved_visit["id"]

    # Associate medications
    meds = [
        ("med1", "Drug A", "10mg", "Once daily", date.today()),
        ("med2", "Drug B", "20mg", "Twice daily", date.today())
    ]
    for mid, drug, dose, freq, start in meds:
        await db.execute(
            "INSERT INTO medications (id, visit_id, drug, dose, frequency, start_date) VALUES (?, ?, ?, ?, ?, ?)",
            (mid, visit_id, drug, dose, freq, start)
        )
    await db.commit()

    retrieved = await repository.get_by_id(visit_id, user_id)
    assert retrieved is not None
    assert "medications" in retrieved
    assert len(retrieved["medications"]) == 2
    assert retrieved["medications"][0]["drug"] in ["Drug A", "Drug B"]
