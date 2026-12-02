"""
app.py - Part 4: a menu-driven explorer for my wellness data.

Run it from the project folder:
    python src/app.py

You can browse the data, run ready-made or your own SQL, see the pandas analysis,
open the charts, and add today's row (which is saved to the CSV and the database).
"""

import argparse
import sqlite3
from datetime import date
from pathlib import Path

import analysis
import db
import queries

MENU = """
==============================================
  Wellness Tracker - explore my daily data
==============================================
  1) Dataset overview
  2) View rows
  3) Ready-made SQL questions
  4) Write my own SQL query
  5) Analysis (pandas)
  6) Charts (matplotlib)
  7) Add a day's record
  8) Rebuild the database from the CSV
  0) Quit
"""


def ask(prompt):
    return input(prompt).strip()


def choose(options, prompt="Choose a number (Enter to go back): "):
    """Show nothing, just read a 1-based number. Returns an index, or None to go back."""
    while True:
        text = ask(prompt)
        if text == "":
            return None
        if text.isdigit() and 1 <= int(text) <= options:
            return int(text) - 1
        print(f"  Please type a number from 1 to {options}, or press Enter to go back.")


def show_table(frame):
    if frame.empty:
        print("(no rows)")
        return
    out = frame.copy()
    for column in out.columns:
        if str(out[column].dtype).startswith("datetime"):
            out[column] = out[column].dt.strftime("%Y-%m-%d")
    print(out.to_string(index=False))


class App:
    def __init__(self, csv_path, db_path):
        self.csv_path = Path(csv_path)
        self.db_path = Path(db_path)
        self.rebuild(quiet_if_clean=True)

    # ------------------------------------------------------------------ helpers
    def rebuild(self, quiet_if_clean=False):
        report = db.load_csv_to_db(self.csv_path, self.db_path, verbose=False)
        if report.flagged or report.rejected or not quiet_if_clean:
            print(report.summary())

    def dataframe(self):
        conn = db.connect(self.db_path)
        try:
            return analysis.load_dataframe(conn)
        finally:
            conn.close()

    def run_sql(self, sql):
        conn = db.connect(self.db_path, read_only=True)  # read-only: typed SQL can never change the data
        try:
            return queries.run_query(conn, sql)
        finally:
            conn.close()

    # ------------------------------------------------------------------ menu actions
    def overview(self):
        df = self.dataframe()
        print("\n" + analysis.report_overview(df))
        print("\nMost recent 5 days:")
        show_table(df.tail(5)[["date", "day_of_week", "water_ml", "feeling", "activity_hours", "sleep_hours"]])

    def view_rows(self):
        text = ask("How many of the most recent days? (Enter = all): ")
        df = self.dataframe()
        if text:
            if not text.isdigit() or int(text) < 1:
                print("  Please enter a whole number.")
                return
            df = df.tail(int(text))
        print()
        show_table(df[["date", "day_of_week", "day_type", "water_ml", "feeling", "activity_hours", "sleep_hours"]])

    def ready_made_sql(self):
        print("\nReady-made questions:")
        for number, (question, _) in enumerate(queries.QUERIES, start=1):
            print(f"  {number}) {question}")
        index = choose(len(queries.QUERIES))
        if index is None:
            return
        question, sql = queries.QUERIES[index]
        print(f"\n{question}\n\nSQL:\n{sql}\n")
        show_table(self.run_sql(sql))

    def custom_sql(self):
        print(f"\nTable: {db.TABLE}")
        print("Columns: date, water_ml, feeling, activity_hours, sleep_hours, day_of_week, day_type")
        print("Example: SELECT date, feeling FROM daily_log WHERE sleep_hours >= 8 ORDER BY date")
        print("(Read-only: you can look at the data but not change it.)")
        sql = ask("SQL> ").rstrip(";").strip()
        if not sql:
            return
        try:
            result = self.run_sql(sql)
        except Exception as error:  # bad SQL, or an attempt to write to the read-only connection
            print(f"  That query didn't work: {error}")
            return
        print()
        show_table(result)

    def analysis_menu(self):
        keys = list(analysis.REPORTS)
        print("\nAnalysis:")
        for number, key in enumerate(keys, start=1):
            print(f"  {number}) {analysis.REPORTS[key][0]}")
        index = choose(len(keys))
        if index is None:
            return
        title, report = analysis.REPORTS[keys[index]]
        print(f"\n=== {title} ===\n{report(self.dataframe())}")

    def charts_menu(self):
        keys = list(analysis.CHARTS)
        print("\nCharts:")
        for number, key in enumerate(keys, start=1):
            print(f"  {number}) {analysis.CHARTS[key][0]}")
        print("  A) Save all charts as PNG files in the charts/ folder")
        while True:
            text = ask("Choose a number, A, or press Enter to go back: ")
            if text == "":
                return
            df = self.dataframe()
            if text.lower() == "a":
                for path in analysis.save_all_charts(df):
                    print(f"  saved {path}")
                return
            if text.isdigit() and 1 <= int(text) <= len(keys):
                print("  Opening the chart window - close it to come back to the menu.")
                analysis.make_chart(keys[int(text) - 1], df, save_dir=None, show=True)
                return
            print(f"  Please type 1-{len(keys)}, A, or press Enter.")

    def add_day(self):
        print("\nAdd a day's record (type q at any prompt to cancel).")
        today = date.today().isoformat()

        while True:
            date_text = ask(f"Date [YYYY-MM-DD, Enter = today {today}]: ") or today
            if date_text.lower() == "q":
                return
            parsed, problem = db.parse_date(date_text)
            if problem:
                print(f"  ! {problem}")
            elif db.date_exists(parsed.isoformat(), self.csv_path):
                print(f"  ! {parsed} is already recorded - one row per day. Press q to cancel.")
            else:
                break

        if parsed.isoformat() != today:
            print("  Reminder: this data must be recorded on the day, not back-filled later.")
            if ask("  Was this really measured on that day? (y/n): ").lower() != "y":
                print("  Cancelled.")
                return

        prompts = {
            "water_ml": "Water drunk (ml, whole number)",
            "feeling": "Overall feeling (1-10, whole number)",
            "activity_hours": "Physical activity (hours, e.g. 1.5)",
            "sleep_hours": "Sleep last night (hours, e.g. 7.5)",
        }
        values = {"date": parsed.isoformat()}
        for name, label in prompts.items():
            while True:
                text = ask(f"{label}: ")
                if text.lower() == "q":
                    print("  Cancelled.")
                    return
                _, problem = db.parse_field(name, text)
                if problem is None:
                    values[name] = text
                    break
                print(f"  ! {problem}. Try again.")

        print("\nAbout to save:")
        for name, value in values.items():
            print(f"  {name:<15} {value}")
        if ask("Save this row? (y/n): ").lower() != "y":
            print("  Not saved.")
            return

        ok, message = db.add_row(values, self.csv_path, self.db_path)
        print(("  " if ok else "  ! ") + message)
        if ok:
            print(f"  Don't forget to commit today's row:  git add {self.csv_path.name} && git commit -m \"Add {values['date']}\"")

    # ------------------------------------------------------------------ main loop
    def run(self):
        actions = {
            "1": self.overview,
            "2": self.view_rows,
            "3": self.ready_made_sql,
            "4": self.custom_sql,
            "5": self.analysis_menu,
            "6": self.charts_menu,
            "7": self.add_day,
            "8": self.rebuild,
        }
        while True:
            print(MENU)
            choice = ask("Choose an option: ")
            if choice == "0":
                print("Bye!")
                return
            action = actions.get(choice)
            if action is None:
                print("  Please choose one of the numbers in the menu.")
                continue
            try:
                action()
            except sqlite3.Error as error:
                print(f"  Database problem: {error}")


def main():
    parser = argparse.ArgumentParser(description="Explore my wellness data.")
    parser.add_argument("--csv", default=db.CSV_PATH, help="path to the CSV (default: data/wellness_data.csv)")
    parser.add_argument("--db", default=db.DB_PATH, help="path to the SQLite file (default: wellness.db)")
    args = parser.parse_args()
    try:
        App(args.csv, args.db).run()
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")


if __name__ == "__main__":
    main()
