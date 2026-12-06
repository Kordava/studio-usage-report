-- Seed a cross-month rental and one March rental in the open month.
INSERT INTO sessions (room, start_minute, end_minute) VALUES
    ('Room A', unixepoch('2024-01-31 23:40:00') / 60, unixepoch('2024-02-01 00:25:00') / 60),
    ('Room A', unixepoch('2024-03-05 13:15:00') / 60, unixepoch('2024-03-05 13:45:00') / 60);
