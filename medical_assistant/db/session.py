import sqlite3
import os
from contextlib import contextmanager

DATABASE_URL = os.environ.get("DATABASE_URL", "medical_assistant.db")
if "postgres://" in DATABASE_URL:
    DATABASE_URL = "medical_assistant.db"
if not os.path.exists(os.path.dirname(os.path.abspath(DATABASE_URL))):
    os.makedirs(os.path.dirname(os.path.abspath(DATABASE_URL)), exist_ok=True)

@contextmanager
def SessionLocal():
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def get_db():
    return SessionLocal()

def init_db():
    with SessionLocal() as conn:
        try:
            with open("migrations/visits_schema.sql", "r") as f:
                conn.executescript(f.read())
            # Removed separate medications_schema.sql as we put it in visits_schema.sql
            conn.commit()
        except sqlite3.OperationalError as e:
            if "already exists" in str(e):
                pass
            else:
                raise e
