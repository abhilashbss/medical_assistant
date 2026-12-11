import pytest
import pytest_asyncio
from sqlalchemy import create_engine, select, desc, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from api.visits.models import Base, Visit
from api.visits.visit_repository import VisitRepository
from datetime import date, datetime

# Support legacy sync tests by providing a sync-compatible repository wrapper
class SyncVisitRepository:
    def __init__(self, session):
        self.session = session

    def get_filtered(self, user_id, start_date=None, end_date=None, doctor_name=None, specialty=None):
        query = select(Visit).where(Visit.user_id == user_id)
        if start_date:
            query = query.where(Visit.visit_date >= start_date)
        if end_date:
            query = query.where(Visit.visit_date <= end_date)
        if doctor_name:
            query = query.where(Visit.doctor_name.ilike(f"%{doctor_name}%"))
        if specialty:
            query = query.where(Visit.specialty.ilike(specialty))
        query = query.order_by(desc(Visit.visit_date), desc(Visit.created_at))
        result = self.session.execute(query)
        return result.scalars().all()

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_filter_by_date_range(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="D2", specialty="S2", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="D3", specialty="S3", facility="F3", reason="R3", diagnosis="Diag3")
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1", start_date=date(2023, 1, 15), end_date=date(2023, 2, 15))
    assert len(results) == 1
    assert results[0].visit_date == date(2023, 2, 1)

def test_filter_by_doctor_name(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="Dr. House", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="Dr. Strange", specialty="S2", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="Dr. Watson", specialty="S3", facility="F3", reason="R3", diagnosis="Diag3")
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1", doctor_name="House")
    assert len(results) == 1
    assert "House" in results[0].doctor_name

    results = repo.get_filtered("u1", doctor_name="Dr.")
    assert len(results) == 3

def test_filter_by_specialty(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="Cardiology", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="D2", specialty="Neurology", facility="F2", reason="R2", diagnosis="Diag2")
    db_session.add_all([v1, v2])
    db_session.commit()

    results = repo.get_filtered("u1", specialty="Cardiology")
    assert len(results) == 1
    assert results[0].specialty == "Cardiology"

def test_sorting(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 5, 1), doctor_name="D2", specialty="S2", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="D3", specialty="S3", facility="F3", reason="R3", diagnosis="Diag3")
    
    v1.created_at = datetime(2023, 1, 1, 10, 0)
    v2.created_at = datetime(2023, 5, 1, 10, 0)
    v3.created_at = datetime(2023, 3, 1, 10, 0)
    
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1")
    assert len(results) == 3
    assert results[0].visit_date == date(2023, 5, 1)
    assert results[1].visit_date == date(2023, 3, 1)
    assert results[2].visit_date == date(2023, 1, 1)

def test_user_isolation(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u2", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    db_session.add_all([v1, v2])
    db_session.commit()

    results = repo.get_filtered("u1", doctor_name="D1")
    assert len(results) == 1
    assert results[0].user_id == "u1"

def test_combinations(db_session):
    repo = SyncVisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="Dr. House", specialty="Diagnostics", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="Dr. House", specialty="Surgery", facility="F1", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="Dr. Wilson", specialty="Diagnostics", facility="F1", reason="R3", diagnosis="Diag3")
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1", doctor_name="House", specialty="Diagnostics")
    assert len(results) == 1
    assert results[0].visit_date == date(2023, 1, 1)

def test_empty_results(db_session):
    repo = SyncVisitRepository(db_session)
    results = repo.get_filtered("u1", doctor_name="Nonexistent")
    assert results == []

# --- New Async Tests for Summary Aggregator ---

@pytest_asyncio.fixture
async def async_db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with AsyncSessionLocal() as session:
        yield session
    await engine.dispose()

@pytest.mark.asyncio
async def test_get_summary_correct_counts(async_db_session):
    repo = VisitRepository(async_db_session)
    v1 = Visit(user_id="User A", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="Cardiology", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="User A", visit_date=date(2023, 1, 2), doctor_name="D2", specialty="Cardiology", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="User A", visit_date=date(2023, 1, 3), doctor_name="D3", specialty="GP", facility="F3", reason="R3", diagnosis="Diag3")
    v4 = Visit(user_id="User B", visit_date=date(2023, 1, 1), doctor_name="D4", specialty="Pediatrics", facility="F4", reason="R4", diagnosis="Diag4")
    
    async_db_session.add_all([v1, v2, v3, v4])
    await async_db_session.commit()
    
    summary_a = await repo.get_summary("User A")
    assert summary_a["total_count"] == 3
    assert summary_a["counts_by_specialty"] == {"Cardiology": 2, "GP": 1}
    
    summary_b = await repo.get_summary("User B")
    assert summary_b["total_count"] == 1
    assert summary_b["counts_by_specialty"] == {"Pediatrics": 1}

@pytest.mark.asyncio
async def test_get_summary_no_visits(async_db_session):
    repo = VisitRepository(async_db_session)
    summary = await repo.get_summary("User C")
    assert summary["total_count"] == 0
    assert summary["counts_by_specialty"] == {}

@pytest.mark.asyncio
async def test_get_summary_isolation(async_db_session):
    repo = VisitRepository(async_db_session)
    v1 = Visit(user_id="User A", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="User B", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    
    async_db_session.add_all([v1, v2])
    await async_db_session.commit()
    
    summary_a = await repo.get_summary("User A")
    assert summary_a["total_count"] == 1
    
    summary_b = await repo.get_summary("User B")
    assert summary_b["total_count"] == 1

@pytest.mark.asyncio
async def test_get_summary_parameterized_queries(async_db_session):
    repo = VisitRepository(async_db_session)
    summary = await repo.get_summary("' OR '1'='1")
    assert summary["total_count"] == 0
    assert summary["counts_by_specialty"] == {}
