"""
db.py - Part 2: load the hand-recorded CSV into SQLite, cleaning and validating on the way in.

The CSV (data/wellness_data.csv) is the source of truth: it is the file I fill in by hand
every day and commit to GitHub. The SQLite database is rebuilt from it each time, so the two
can never drift apart.

Run directly to rebuild the database and print a validation report:
    python src/db.py
"""

import csv
import math
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "wellness_data.csv"
DB_PATH = ROOT / "wellness.db"
TABLE = "daily_log"

# The columns I record by hand (in this order in the CSV).
CSV_COLUMNS = ["date", "water_ml", "feeling", "activity_hours", "sleep_hours"]

# field -> (python type, lowest allowed value, highest allowed value)
# A value outside its range is almost certainly a typo, so it is flagged and not stored.
FIELD_RULES = {
    "water_ml": (int, 0, 6000),
    "feeling": (int, 1, 10),
    "activity_hours": (float, 0, 12),
    "sleep_hours": (float, 0, 16),
}


def _column_sql(name, sql_type):
    _, low, high = FIELD_RULES[name]
    return f"{name} {sql_type} CHECK ({name} BETWEEN {low} AND {high})"


CREATE_TABLE_SQL = f"""
CREATE TABLE {TABLE} (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT NOT NULL UNIQUE,
    {_column_sql("water_ml", "INTEGER")},
    {_column_sql("feeling", "INTEGER")},
    {_column_sql("activity_hours", "REAL")},
    {_column_sql("sleep_hours", "REAL")},
    day_of_week TEXT NOT NULL,
    day_type    TEXT NOT NULL CHECK (day_type IN ('weekday', 'weekend'))
)
"""

INSERT_SQL = f"""
INSERT INTO {TABLE}
    (date, water_ml, feeling, activity_hours, sleep_hours, day_of_week, day_type)
VALUES
    (:date, :water_ml, :feeling, :activity_hours, :sleep_hours, :day_of_week, :day_type)
"""


# --------------------------------------------------------------------------- validation

def parse_date(text):
    """Return (date, problem). Dates must be YYYY-MM-DD and not in the future."""
    text = "" if text is None else str(text).strip()
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None, f"'{text}' is not a valid date (use YYYY-MM-DD)"
    if parsed > date.today():
        return None, f"{parsed} is in the future"
    return parsed, None


def parse_field(name, text):
    """Check one numeric field. Return (value, problem); value is None if there is a problem."""
    kind, low, high = FIELD_RULES[name]
    text = "" if text is None else str(text).strip()
    if text == "":
        return None, "missing"
    try:
        number = float(text)
    except ValueError:
        return None, f"'{text}' is not a number"
    if not math.isfinite(number):
        return None, f"'{text}' is not a usable number"
    if kind is int:
        if number != int(number):
            return None, f"{text} is not a whole number"
        number = int(number)
    if not (low <= number <= high):
        return None, f"{number} is out of range ({low} to {high})"
    return number, None


def build_row(raw):
    """
    Clean one CSV row. Returns (row, problems).
      - row is None when the row has to be rejected (bad date).
      - problems lists every field that was missing / not a number / out of range;
        those fields are stored as NULL so the rest of the row is still usable.
    """
    parsed_date, problem = parse_date(raw.get("date"))
    if problem:
        return None, [f"date: {problem}"]

    row = {"date": parsed_date.isoformat()}
    problems = []
    for name in FIELD_RULES:
        value, problem = parse_field(name, raw.get(name))
        if problem:
            problems.append(f"{name}: {problem}")
        row[name] = value

    # Derived categorical columns, worked out from the date (not hand-recorded).
    row["day_of_week"] = parsed_date.strftime("%A")
    row["day_type"] = "weekend" if parsed_date.weekday() >= 5 else "weekday"
    return row, problems


# --------------------------------------------------------------------------- loading

@dataclass
class LoadReport:
    rows_read: int = 0
    rows_loaded: int = 0
    rejected: list = field(default_factory=list)  # (csv line number, reason)
    flagged: list = field(default_factory=list)   # (csv line number, date, [problems])

    def summary(self):
        lines = [f"Read {self.rows_read} data row(s) from the CSV, loaded {self.rows_loaded} into the database."]
        for line_no, reason in self.rejected:
            lines.append(f"  REJECTED  line {line_no}: {reason}")
        for line_no, day, problems in self.flagged:
            lines.append(f"  FLAGGED   line {line_no} ({day}): {'; '.join(problems)} -> stored as NULL")
        if not self.rejected and not self.flagged:
            lines.append("  No problems found: every value passed the type and range checks.")
        return "\n".join(lines)


def load_csv_to_db(csv_path=CSV_PATH, db_path=DB_PATH, verbose=True):
    """Rebuild the database table from the CSV. Returns a LoadReport."""
    report = LoadReport()
    rows = []
    seen_dates = set()

    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing_columns = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
        if missing_columns:
            raise ValueError(f"CSV is missing column(s): {', '.join(missing_columns)}")

        for raw in reader:
            line_no = reader.line_num  # the real line in the file, even if blank lines were skipped
            if not any(str(raw.get(c) or "").strip() for c in CSV_COLUMNS):
                continue  # a row of only commas/spaces
            report.rows_read += 1

            row, problems = build_row(raw)
            if row is None:
                report.rejected.append((line_no, "; ".join(problems)))
                continue
            if row["date"] in seen_dates:
                report.rejected.append((line_no, f"duplicate date {row['date']}"))
                continue
            seen_dates.add(row["date"])
            if problems:
                report.flagged.append((line_no, row["date"], problems))
            rows.append(row)

    rows.sort(key=lambda r: r["date"])

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(f"DROP TABLE IF EXISTS {TABLE}")
        conn.execute(CREATE_TABLE_SQL)
        conn.executemany(INSERT_SQL, rows)
        conn.commit()
    finally:
        conn.close()

    report.rows_loaded = len(rows)
    if verbose:
        print(report.summary())
    return report


def connect(db_path=DB_PATH, read_only=False):
    """Open the database. read_only=True is used for user-typed SQL so it can never change data."""
    if read_only:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        return sqlite3.connect(uri, uri=True)
    return sqlite3.connect(db_path)


def ensure_db(csv_path=CSV_PATH, db_path=DB_PATH):
    if not Path(db_path).exists():
        load_csv_to_db(csv_path, db_path, verbose=False)


# --------------------------------------------------------------------------- adding a day

def date_exists(date_text, csv_path=CSV_PATH):
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        return any((r.get("date") or "").strip() == date_text for r in csv.DictReader(handle))


def add_row(values, csv_path=CSV_PATH, db_path=DB_PATH):
    """
    Add one new day. `values` maps each of CSV_COLUMNS to text/number.
    The row is validated strictly, appended to the CSV (the committed record),
    and the database is rebuilt from it. Returns (ok, message).
    """
    row, problems = build_row(values)
    if row is None or problems:
        return False, "; ".join(problems)
    if date_exists(row["date"], csv_path):
        return False, f"{row['date']} is already in the CSV - one row per day."

    csv_path = Path(csv_path)
    needs_newline = False
    if csv_path.stat().st_size > 0:
        with open(csv_path, "rb") as handle:
            handle.seek(-1, 2)
            needs_newline = handle.read(1) not in (b"\n", b"\r")

    with open(csv_path, "a", newline="", encoding="utf-8") as handle:
        if needs_newline:
            handle.write("\n")
        csv.writer(handle, lineterminator="\n").writerow([
            row["date"], row["water_ml"], row["feeling"],
            f"{row['activity_hours']:.1f}", f"{row['sleep_hours']:.1f}",
        ])

    load_csv_to_db(csv_path, db_path, verbose=False)
    return True, f"Saved {row['date']} to {csv_path.name} and the database."


if __name__ == "__main__":
    load_csv_to_db()
    print(f"Database written to {DB_PATH}")
