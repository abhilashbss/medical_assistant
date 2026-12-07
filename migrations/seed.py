import sqlite3
import os

DATABASE_PATH = "medical_assistant.db"

def seed_database():
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    # Create tables if they don't exist
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT NOT NULL
    )""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visits (
        id TEXT PRIMARY KEY,
        user_id TEXT REFERENCES users(id),
        visit_date DATE,
        doctor_name TEXT
    )""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medications (
        id TEXT PRIMARY KEY,
        visit_id TEXT REFERENCES visits(id),
        name TEXT,
        dosage TEXT,
        start_date DATE,
        end_date DATE,
        created_at TIMESTAMP
    )""")

    # Seed data
    users = [('user-1', 'user1@example.com')]
    visits = [
        ('v1', 'user-1', '2023-01-01', 'Dr. Smith'),
        ('v2', 'user-1', '2023-02-01', 'Dr. Jones')
    ]
    medications = [
        ('med-123', 'v1', 'Lisinopril', '10mg', '2023-01-01', '2026-12-31', '2023-01-01 10:00:00'),
        ('med-456', 'v2', 'Metformin', '500mg', '2023-02-01', '2026-12-31', '2023-02-01 10:00:00'),
        ('med-exp', 'v1', 'OldMed', '1mg', '2020-01-01', '2021-01-01', '2020-01-01 10:00:00')
    ]

    cursor.executemany("INSERT OR REPLACE INTO users (id, email) VALUES (?, ?)", users)
    cursor.executemany("INSERT OR REPLACE INTO visits (id, user_id, visit_date, doctor_name) VALUES (?, ?, ?, ?)", visits)
    cursor.executemany("INSERT OR REPLACE INTO medications VALUES (?, ?, ?, ?, ?, ?, ?)", medications)

    conn.commit()
    conn.close()
    print("Database seeded successfully")

if __name__ == "__main__":
    seed_database()
