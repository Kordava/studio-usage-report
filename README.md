# Studio Usage Report

Recording studio operators can export rental minutes by room and completed UTC calendar month. In the synthetic example, Room A is rented from January 31 at 23:40 to February 1 at 00:25. The report as of March 10 lists 20 minutes in January and 25 in February and excludes the open month of March.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Use CPython 3.12.x with SQLite enabled and a POSIX shell. The demo and tests were verified on Linux with CPython 3.12.3 and SQLite 3.45.1. Start in the `studio-usage-report` directory of a clean source copy.

Install the executable zipapp and create two SQLite inputs from the [schema](examples/schema.sql) and the [demo](examples/demo.sql) and [alternate fixtures](examples/alternate.sql):

```bash
work_dir=$(mktemp -d)
mkdir "$work_dir/install" "$work_dir/run"
python3.12 -m zipapp src -p '/usr/bin/env python3.12' -o "$work_dir/install/studio-usage-report"
python3.12 - "$work_dir/run" <<'PY'
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

examples = Path("examples")
schema = (examples / "schema.sql").read_text()
for name in ("demo", "alternate"):
    with closing(sqlite3.connect(Path(sys.argv[1]) / f"{name}.sqlite")) as database:
        database.executescript(schema + (examples / f"{name}.sql").read_text())
PY
```

Run the installed command outside the source directory and compare both reports with the expected rows:

```bash
(
  set -e
  cd "$work_dir/run"
  ../install/studio-usage-report demo.sqlite --as-of 2024-03-10 > demo.csv
  cat demo.csv
  diff -u demo.csv - <<'EXPECTED'
month,room,minutes
2024-01,Room A,20
2024-02,Room A,25
EXPECTED
  ../install/studio-usage-report alternate.sqlite --as-of 2024-03-10 > alternate.csv
  diff -u alternate.csv - <<'EXPECTED'
month,room,minutes
2024-01,Room C,2
2024-02,Room B,15
2024-02,Room C,1
EXPECTED
)
```

Room A has 45 minutes in total. In the alternate database, the Room B session ending at midnight contributes its full ten minutes to February. A second Room B session contributes five more minutes up to midnight. The report lists each room and month with positive usage and counts each recorded session separately.

Run the full test suite from the source directory:

```bash
python3.12 -m unittest discover -s tests -v
```

## Split sessions at month boundaries

Grouping by a session's start date would assign all 45 demo minutes to January. The [report](src/__main__.py) treats each session as a half-open interval of whole UTC minutes. It counts only the part before the first day of the open month and uses the next month boundary as the exclusive end of each slice. The [integration tests](tests/test_report.py) cover midnight, a leap day, a year boundary, and a missing database through the installed command.
