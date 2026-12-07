---
kind: testing
applies_to: e2e_proof
tags: ["proof", "python"]
reader: both
verified: 2026-12-07
refs: ["medical_assistant/models/medication.py", "medical_assistant/routes/medications.py", "medical_assistant/routes/visits.py"]
---
# How to prove a feature in this project

<!-- runctl:proof:begin -->
Measured by a proof run on 2026-12-07 (stack: python).

## Start the app

- setup: `python migrations/seed.py`
- serve: `$( [ -x .venv/bin/python ] && echo .venv/bin/python || { [ -x venv/bin/python ] && echo venv/bin/python; } || echo python3 ) -m uvicorn medical_assistant.main:app --host 127.0.0.1 --port $PORT` (the daemon sets $PORT)

## Seed and sign in

- Run `python -c "from medical_assistant.db.session import SessionLocal
with SessionLoc`: `python -c "from medical_assistant.db.session import SessionLocal
with SessionLocal() as conn:
    cursor = conn.cursor()
    cursor.execute('DELETE FROM medications')
    cursor.execute('DELETE FROM v`
- Run `python -c "from medical_assistant.db.session import SessionLocal
with SessionLoc`: `python -c "from medical_assistant.db.session import SessionLocal
with SessionLocal() as conn:
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO medications (id, visit_id, name, dos`
- Run `python -c "from medical_assistant.db.session import SessionLocal
with SessionLoc`: `python -c "from medical_assistant.db.session import SessionLocal
with SessionLocal() as conn:
    cursor = conn.cursor()
    cursor.execute('DELETE FROM medications')
    cursor.execute('DELETE FROM v`

## What reaches the code

- Changed: 4 codes, 2 migrations, 2 models, 4 routes
- Reached by: POST /visits/, GET /visits/{visitId}, GET /visits/, PUT /visits/{visitId}, DELETE /visits/{visitId}, POST /visits/{visitId}/medications
<!-- runctl:proof:end -->
