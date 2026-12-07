---
kind: testing
applies_to: design, tests, e2e, repair
tags: ["testing", "environment", "setup"]
reader: both
verified: 2026-12-07
refs: []
---
# How to prepare, run and test this project

<!-- runctl:proof:begin -->
Steps that passing runs used. If a step fails now, the repository changed since: fix the step here, not the feature.

## Whole project

### Prepare
- `python -c 'from medical_assistant.db.session import init_db; init_db()'` (verified 2026-12-07, Visit medication recording and retrieval)

### Start
- api: `python -m uvicorn medical_assistant.main:app --host 127.0.0.1 --port $PORT` (the port comes from $PORT; never a fixed one) (verified 2026-12-07, Visit medication recording and retrieval)

### Ways in
- the end-to-end workflows go through: api (verified 2026-12-07, Visit medication recording and retrieval)

### Run the tests
- unit tests: `pytest tests/test_medication_unit.py` (verified 2026-12-07, Visit medication recording and retrieval)
- functional tests: `pytest tests/functional/test_medication_recording.py -v` (verified 2026-12-07, Visit medication recording and retrieval)
- unit tests: `pytest tests/test_visit_api.py -v` (verified 2026-12-07, Visit medication recording and retrieval)
- functional tests: `pytest tests/functional/test_visit_meds_functional.py -v` (verified 2026-12-07, Visit medication recording and retrieval)
- end to end: `python -m pytest tests/e2e/test_visit_medications.py -v` (one test per workflow, named for it; the software is started first and its address is in $SEE_APP_URL when it has one) (verified 2026-12-07, Visit medication recording and retrieval)
<!-- runctl:proof:end -->
