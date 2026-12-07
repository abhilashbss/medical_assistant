import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi import HTTPException
from api.visit_meds import link_medication, get_visit_medications, unlink_medication

@pytest.fixture
def mock_db():
    return AsyncMock()

@pytest.fixture
def mock_request():
    request = MagicMock()
    request.headers = {"user_id": "user_123"}
    return request

@pytest.mark.asyncio
async def test_link_success(mock_db, mock_request):
    # Both owned by user -> 201
    visit_id = 1
    med_id = 10
    mock_visit = MagicMock(id=visit_id, user_id="user_123")
    mock_med = MagicMock(id=med_id, user_id="user_123")
    
    # Side effects for: visit check, med check, duplicate check
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: mock_visit),
        MagicMock(scalar_one_or_none=lambda: mock_med),
        MagicMock(scalar_one_or_none=lambda: None),
    ]
    
    response = await link_medication(visit_id, med_id, mock_request, mock_db)
    assert response == {"message": "Medication linked successfully"}

@pytest.mark.asyncio
async def test_link_wrong_visit_owner(mock_db, mock_request):
    # Visit owner != user -> 404
    visit_id = 1
    med_id = 10
    mock_visit = MagicMock(id=visit_id, user_id="wrong_user")
    mock_db.execute.side_effect = [MagicMock(scalar_one_or_none=lambda: mock_visit)]
    
    with pytest.raises(HTTPException) as exc:
        await link_medication(visit_id, med_id, mock_request, mock_db)
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_link_wrong_med_owner(mock_db, mock_request):
    # Med owner != user -> 404
    visit_id = 1
    med_id = 10
    mock_visit = MagicMock(id=visit_id, user_id="user_123")
    mock_med = MagicMock(id=med_id, user_id="wrong_user")
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: mock_visit),
        MagicMock(scalar_one_or_none=lambda: mock_med),
    ]
    
    with pytest.raises(HTTPException) as exc:
        await link_medication(visit_id, med_id, mock_request, mock_db)
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_link_missing_resource(mock_db, mock_request):
    # ID not in DB -> 404
    visit_id = 999
    med_id = 10
    mock_db.execute.side_effect = [MagicMock(scalar_one_or_none=lambda: None)]
    
    with pytest.raises(HTTPException) as exc:
        await link_medication(visit_id, med_id, mock_request, mock_db)
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_link_duplicate(mock_db, mock_request):
    # Same link exists -> 409
    visit_id = 1
    med_id = 10
    mock_visit = MagicMock(id=visit_id, user_id="user_123")
    mock_med = MagicMock(id=med_id, user_id="user_123")
    
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: mock_visit),
        MagicMock(scalar_one_or_none=lambda: mock_med),
        MagicMock(scalar_one_or_none=lambda: MagicMock()), 
    ]
    
    with pytest.raises(HTTPException) as exc:
        await link_medication(visit_id, med_id, mock_request, mock_db)
    assert exc.value.status_code == 409

@pytest.mark.asyncio
async def test_get_meds_success(mock_db, mock_request):
    # Valid visit -> returns list
    visit_id = 1
    mock_visit = MagicMock(id=visit_id, user_id="user_123")
    mock_meds = [MagicMock(id=10, name="Med A", user_id="user_123"), MagicMock(id=11, name="Med B", user_id="user_123")]
    
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: mock_visit),
        MagicMock(scalars=lambda: MagicMock(all=lambda: mock_meds)),
    ]
    
    result = await get_visit_medications(visit_id, mock_request, mock_db)
    assert len(result) == 2

@pytest.mark.asyncio
async def test_get_meds_unauthorized(mock_db, mock_request):
    # Visit owner != user -> 404
    visit_id = 1
    mock_visit = MagicMock(id=visit_id, user_id="wrong_user")
    mock_db.execute.side_effect = [MagicMock(scalar_one_or_none=lambda: mock_visit)]
    
    with pytest.raises(HTTPException) as exc:
        await get_visit_medications(visit_id, mock_request, mock_db)
    assert exc.value.status_code == 404
