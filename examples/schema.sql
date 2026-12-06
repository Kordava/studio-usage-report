-- Store positive-length studio rentals at UTC whole-minute precision.
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    room TEXT NOT NULL CHECK (length(trim(room)) > 0),
    start_minute INTEGER NOT NULL CHECK (start_minute >= -1035593280),
    end_minute INTEGER NOT NULL CHECK (end_minute > start_minute AND end_minute <= 4223371679)
) STRICT;
CREATE INDEX sessions_by_start ON sessions (start_minute);
