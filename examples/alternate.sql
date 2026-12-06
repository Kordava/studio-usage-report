-- Seed midnight, leap-day, open-month and multiple-room cases.
INSERT INTO sessions (room, start_minute, end_minute) VALUES
    ('Room B', unixepoch('2024-02-29 23:50:00') / 60, unixepoch('2024-03-01 00:00:00') / 60),
    ('Room B', unixepoch('2024-02-29 23:55:00') / 60, unixepoch('2024-03-01 00:09:00') / 60),
    ('Room C', unixepoch('2024-01-31 23:58:00') / 60, unixepoch('2024-02-01 00:01:00') / 60),
    ('Room B', unixepoch('2024-03-01 00:00:00') / 60, unixepoch('2024-03-01 00:25:00') / 60);
