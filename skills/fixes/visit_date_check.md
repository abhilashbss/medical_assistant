---
type: fix
---
SQLite `CHECK` constraints using `date('now')` are non-deterministic and can cause `sqlite3.OperationalError` during inserts. Removed the `CHECK(visit_date <= date('now'))` constraint from `migrations/visits_schema.sql` to ensure reliable database inserts during testing and production in SQLite environments.
