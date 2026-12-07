---
kind: fix
applies_to: tests/functional
tags: [env, pytest]
reader: dev
verified: 2026-12-07
refs: [tests/functional/test_medications_aggregator.py]
---
# Missing SEE_API_URL in functional tests

Symptom: Functional tests fail with `RuntimeError: SEE_API_URL is not set`.
Root cause: The tests expect an environment variable for the API URL which is not provided by default in the local development environment or standard pytest runs.
Fix: Provide a default fallback URL (e.g., `http://127.0.0.1:8000`) in the `get_api_url` helper.
When it applies: Whenever creating functional tests that perform HTTP requests to the API.
