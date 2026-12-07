import sqlite3
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "medical_assistant.db")
if "postgres://" in DATABASE_URL:
    DATABASE_URL = "medical_assistant.db"
if not os.path.exists(os.path.dirname(os.path.abspath(DATABASE_URL))):
    os.makedirs(os.path.dirname(os.path.abspath(DATABASE_URL)), exist_ok=True)

def get_db():
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    try:
        with open("migrations/visits_schema.sql", "r") as f:
            conn.executescript(f.read())
        with open("migrations/medications_schema.sql", "r") as f:
            conn.executescript(f.read())
        conn.commit()
    except sqlite3.OperationalError as e:
        if "already exists" in str(e):
            pass
        else:
            raise e
    finally:
        conn.close()
