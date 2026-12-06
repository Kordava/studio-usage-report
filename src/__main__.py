"""Report studio rental minutes per room and closed UTC calendar month."""

import argparse
from collections import Counter
from contextlib import closing
import csv
from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys


EPOCH = date(1970, 1, 1)
MINUTES_PER_DAY = 24 * 60


def month_start(day):
    """Return the first day of the UTC month containing the given date."""
    return day.replace(day=1)


def following_month(day):
    """Return the first day of the next month."""
    if day.month == 12:
        return date(day.year + 1, 1, 1)
    return date(day.year, day.month + 1, 1)


def unix_minute(day):
    """Convert UTC midnight on a date to a whole Unix minute."""
    return (day - EPOCH).days * MINUTES_PER_DAY


def report(database, as_of):
    """Sum the parts of each rental session that fall in closed months."""
    cutoff = unix_minute(month_start(as_of))
    totals = Counter()
    uri = f"{database.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        sessions = connection.execute(
            "SELECT room, start_minute, min(end_minute, ?) FROM sessions"
            " WHERE start_minute < ?",
            (cutoff, cutoff),
        )
        for room, start, end in sessions:
            month = month_start(EPOCH + timedelta(days=start // MINUTES_PER_DAY))
            while start < end:
                next_month = following_month(month)
                stop = min(end, unix_minute(next_month))
                totals[month, room] += stop - start
                start = stop
                month = next_month
    return totals


def main():
    """Parse the report inputs and write a deterministic CSV to standard output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="SQLite database with a sessions table")
    parser.add_argument("--as-of", required=True, help="report date in YYYY-MM-DD (UTC)")
    args = parser.parse_args()
    try:
        as_of = date.fromisoformat(args.as_of)
        if as_of.isoformat() != args.as_of:
            raise ValueError("report date must use YYYY-MM-DD")
        totals = report(args.database, as_of)
    except (ValueError, TypeError, OverflowError, sqlite3.Error) as error:
        parser.exit(1, f"studio-usage-report: {error}\n")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["month", "room", "minutes"])
    for (month, room), minutes in sorted(totals.items()):
        writer.writerow([month.isoformat()[:7], room, minutes])


if __name__ == "__main__":
    main()
