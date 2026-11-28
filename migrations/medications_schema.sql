CREATE TABLE medications (
    id UUID PRIMARY KEY,
    visit_id UUID NOT NULL REFERENCES visits(id),
    drug TEXT NOT NULL,
    dose TEXT NOT NULL,
    frequency TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    CONSTRAINT fk_visit FOREIGN KEY (visit_id) REFERENCES visits(id)
);
