---
kind: trap
applies_to: e2e_runner
tags: [postgresql, sqlite, env]
reader: steward
verified: 2026-12-07
refs: [.see/env.json]
---
# Postgres missing in sandbox image

The E2E runner may report a failure saying "the app needs PostgreSQL, and the sandbox image has no PostgreSQL", even if the tests passed. This is often a false positive caused by the runner's environment check. 

Fix by explicitly pointing `DATABASE_URL` to SQLite in `.see/env.json` to satisfy the check and the app.
