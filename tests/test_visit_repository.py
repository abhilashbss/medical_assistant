import pytest
from sqlalchemy import create_engine, select, desc
from sqlalchemy.orm import sessionmaker
from api.visits.models import Base, Visit
from datetime import date, datetime

class VisitRepository:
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
    repo = VisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="D2", specialty="S2", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="D3", specialty="S3", facility="F3", reason="R3", diagnosis="Diag3")
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1", start_date=date(2023, 1, 15), end_date=date(2023, 2, 15))
    assert len(results) == 1
    assert results[0].visit_date == date(2023, 2, 1)

def test_filter_by_doctor_name(db_session):
    repo = VisitRepository(db_session)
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
    repo = VisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="Cardiology", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="D2", specialty="Neurology", facility="F2", reason="R2", diagnosis="Diag2")
    db_session.add_all([v1, v2])
    db_session.commit()

    results = repo.get_filtered("u1", specialty="Cardiology")
    assert len(results) == 1
    assert results[0].specialty == "Cardiology"

def test_sorting(db_session):
    repo = VisitRepository(db_session)
    # Create visits with specific dates and created_at
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 5, 1), doctor_name="D2", specialty="S2", facility="F2", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="D3", specialty="S3", facility="F3", reason="R3", diagnosis="Diag3")
    
    # For created_at sorting, we can manually set them or rely on order of insertion if using a real DB, 
    # but in memory SQLite might need explicit values for precise tests.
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
    repo = VisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u2", visit_date=date(2023, 1, 1), doctor_name="D1", specialty="S1", facility="F1", reason="R1", diagnosis="Diag1")
    db_session.add_all([v1, v2])
    db_session.commit()

    results = repo.get_filtered("u1", doctor_name="D1")
    assert len(results) == 1
    assert results[0].user_id == "u1"

def test_combinations(db_session):
    repo = VisitRepository(db_session)
    v1 = Visit(user_id="u1", visit_date=date(2023, 1, 1), doctor_name="Dr. House", specialty="Diagnostics", facility="F1", reason="R1", diagnosis="Diag1")
    v2 = Visit(user_id="u1", visit_date=date(2023, 2, 1), doctor_name="Dr. House", specialty="Surgery", facility="F1", reason="R2", diagnosis="Diag2")
    v3 = Visit(user_id="u1", visit_date=date(2023, 3, 1), doctor_name="Dr. Wilson", specialty="Diagnostics", facility="F1", reason="R3", diagnosis="Diag3")
    db_session.add_all([v1, v2, v3])
    db_session.commit()

    results = repo.get_filtered("u1", doctor_name="House", specialty="Diagnostics")
    assert len(results) == 1
    assert results[0].visit_date == date(2023, 1, 1)

def test_empty_results(db_session):
    repo = VisitRepository(db_session)
    results = repo.get_filtered("u1", doctor_name="Nonexistent")
    assert results == []
