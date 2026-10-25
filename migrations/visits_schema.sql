CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS visits (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    visit_date DATE NOT NULL CHECK(visit_date <= date('now')),
    doctor_name TEXT NOT NULL,
    specialty TEXT,
    facility TEXT,
    reason TEXT,
    diagnosis TEXT,
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_visits_user_date ON visits(user_id, visit_date DESC);
CREATE INDEX IF NOT EXISTS idx_visits_user_doctor ON visits(user_id, doctor_name);
