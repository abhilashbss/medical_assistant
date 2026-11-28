---
kind: testing
applies_to: e2e_proof
tags: ["proof", "python"]
reader: both
verified: 2026-11-28
refs: ["medical_assistant/models/medication.py", "medical_assistant/routes/medications.py", "medical_assistant/routes/visits.py"]
---
# How to prove a feature in this project

<!-- runctl:proof:begin -->
Measured by a proof run on 2026-11-28 (stack: python).

## Start the app

- setup: `python -m pytest tests/functional/setup_test_db.py`
- serve: `$( [ -x .venv/bin/python ] && echo .venv/bin/python || { [ -x venv/bin/python ] && echo venv/bin/python; } || echo python3 ) -m uvicorn medical_assistant.main:app --host 127.0.0.1 --port $PORT` (the daemon sets $PORT)

## Seed and sign in

- Run `python -c "import uuid; from medical_assistant.db.session import get_db; conn = `: `python -c "import uuid; from medical_assistant.db.session import get_db; conn = get_db(); cursor = conn.cursor(); visit_id = 'visit-123'; cursor.execute('INSERT OR REPLACE INTO visits (id, user_id, vi`
- Run `python -c "import uuid; from medical_assistant.db.session import get_db; conn = `: `python -c "import uuid; from medical_assistant.db.session import get_db; conn = get_db(); cursor = conn.cursor(); visit_id = 'visit-456'; cursor.execute('INSERT OR REPLACE INTO visits (id, user_id, vi`
- Run `python -c "import uuid; from medical_assistant.db.session import get_db; conn = `: `python -c "import uuid; from medical_assistant.db.session import get_db; conn = get_db(); cursor = conn.cursor(); visit_id = 'visit-789'; cursor.execute('INSERT OR REPLACE INTO visits (id, user_id, vi`

## What reaches the code

- Changed: 2 codes, 2 migrations, 1 model, 2 routes
- Reached by: POST /visits/, GET /visits/{visitId}, GET /visits/, PUT /visits/{visitId}, DELETE /visits/{visitId}, POST /visits/{visitId}/medications
<!-- runctl:proof:end -->
