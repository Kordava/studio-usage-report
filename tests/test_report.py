"""Verify report behavior through the executable zipapp and SQLite fixtures."""

from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipapp


ROOT = Path(__file__).resolve().parents[1]


class ReportTest(unittest.TestCase):
    """Exercise the installed report command outside its source directory."""

    def setUp(self):
        """Build the executable app and create an empty report database."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.app = self.work / "studio-usage-report"
        self.db = self.work / "data #1.sqlite"
        zipapp.create_archive(ROOT / "src", self.app, interpreter=sys.executable)
        self.load("schema.sql")

    def load(self, fixture):
        """Apply a fixture from the documented examples directory."""
        with closing(sqlite3.connect(self.db)) as connection:
            connection.executescript((ROOT / "examples" / fixture).read_text(encoding="utf-8"))

    def invoke(self, as_of):
        """Run the installed report from the temporary work directory."""
        return subprocess.run(
            [str(self.app), str(self.db), "--as-of", as_of], cwd=self.work,
            capture_output=True, text=True, timeout=5,
        )

    def test_closed_months_and_read_only_database(self):
        """Split the fixture into 20 January and 25 February minutes without changing the database."""
        self.load("demo.sql")
        original = self.db.read_bytes()
        result = self.invoke("2024-03-10")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "month,room,minutes\n2024-01,Room A,20\n2024-02,Room A,25\n")
        self.assertEqual(self.db.read_bytes(), original)

    def test_exact_midnight_and_open_month_clipping(self):
        """Count both rooms and clip a session that extends into the open month."""
        self.load("alternate.sql")
        result = self.invoke("2024-03-10")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "month,room,minutes\n2024-01,Room C,2\n2024-02,Room B,15\n2024-02,Room C,1\n")

    def test_year_boundary_and_full_leap_month(self):
        """Allocate all minutes across a year change and two full months."""
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute(
                "INSERT INTO sessions (room, start_minute, end_minute) VALUES "
                "('Room A', unixepoch('2023-12-31 23:59:00') / 60, unixepoch('2024-03-01 00:00:00') / 60)"
            )
        result = self.invoke("2024-03-01")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "month,room,minutes\n2023-12,Room A,1\n2024-01,Room A,44640\n2024-02,Room A,41760\n")

    def test_missing_database_does_not_create_file(self):
        """Reject an absent database without producing a CSV or creating it."""
        self.db.unlink()
        result = self.invoke("2024-03-10")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unable to open database file", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertFalse(self.db.exists())

    def test_invalid_date_has_no_report(self):
        """Reject an invalid calendar date before printing report rows."""
        result = self.invoke("2024-02-30")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("day is out of range", result.stderr)
        self.assertEqual(result.stdout, "")
