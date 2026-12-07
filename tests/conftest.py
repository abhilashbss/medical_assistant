import pytest
import pygments.unistring
if not hasattr(pygments.unistring, 'xid_start'):
    pygments.unistring.xid_start = r'[a-zA-Z_]'
if not hasattr(pygments.unistring, 'xid_continue'):
    pygments.unistring.xid_continue = r'[a-zA-Z0-9_]'

import aiosqlite
import os
import tempfile
from medical_assistant.db.session import init_db

@pytest.fixture
async def db():
    # Use a temporary file for SQLite to ensure persistence and avoid :memory: issues with multiple connections
    db_fd, db_path = tempfile.mkstemp()
    try:
        async with aiosqlite.connect(db_path) as conn:
            conn.row_factory = aiosqlite.Row
            with open("migrations/visits_schema.sql", "r") as f:
                await conn.executescript(f.read())
            await conn.commit()
            yield conn
    finally:
        os.close(db_fd)
        if os.path.exists(db_path):
            os.remove(db_path)

@pytest.fixture
async def repository(db):
    from medical_assistant.db.repository import VisitRepository
    return VisitRepository(db)

@pytest.fixture(autouse=True)
def setup_db():
    from medical_assistant.db.session import init_db
    init_db()
