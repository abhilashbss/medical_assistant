import pytest
import sqlite3
import os


def setup_test_db():
    """Seeds the test database with required tables and initial data for E2E tests."""
    db_path = os.getenv("DATABASE_URL", "medical_assistant.db")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visits (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        visit_date TEXT NOT NULL,
        doctor_name TEXT NOT NULL,
        specialty TEXT,
        facility TEXT,
        reason TEXT,
        diagnosis TEXT,
        notes TEXT,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")


    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medications (
        id TEXT PRIMARY KEY,
        visit_id TEXT NOT NULL,
        drug TEXT NOT NULL,
        dose TEXT NOT NULL,
        frequency TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT,
        FOREIGN KEY (visit_id) REFERENCES visits(id)
    )""")

    # Seed a user
    user_id = "u1-test-uuid"
    cursor.execute("INSERT OR REPLACE INTO users (id, email) VALUES (?, ?)", 
                   (user_id, "test@example.com"))

    # Seed a visit
    visit_id = "v1-test-uuid"
    cursor.execute("INSERT OR REPLACE INTO visits (id, user_id, visit_date, doctor_name, specialty) VALUES (?, ?, ?, ?, ?)", 
                   (visit_id, user_id, "2023-01-01", "Dr. Seed", "General"))


    med_id1 = "m1-test-uuid"
    cursor.execute("INSERT OR REPLACE INTO medications (id, visit_id, drug, dose, frequency, start_date) VALUES (?, ?, ?, ?, ?, ?)",
                   (med_id1, visit_id, "Aspirin", "100mg", "Daily", "2023-01-01"))

    conn.commit()
    conn.close()

def test_setup_execution():
    """Executing this test actually performs the database setup."""
    setup_test_db()
    assert True
