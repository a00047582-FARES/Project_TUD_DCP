# Part 2: load the CSV into a SQLite database, check it, and run a few SQL queries
import sqlite3
from pathlib import Path
import pandas as pd

folder = Path(__file__).parent
df = pd.read_csv(folder / "data" / "wellness_data.csv")

# --- clean / validate ---
print("Missing values:", df.isna().sum().sum())
bad = df[(df["feeling"] < 1) | (df["feeling"] > 10)]
print("Feeling values outside 1-10:", len(bad))
df = df.dropna().drop_duplicates(subset="date")

# --- save to database ---
conn = sqlite3.connect(folder / "wellness.db")
df.to_sql("daily_log", conn, if_exists="replace", index=False)
print("Loaded", len(df), "rows\n")

# --- SQL queries ---
print("Average feeling and number of days:")
print(pd.read_sql("SELECT COUNT(*) AS days, AVG(feeling) AS avg_feeling FROM daily_log", conn), "\n")

print("Days with less than 7 hours sleep (WHERE):")
print(pd.read_sql("SELECT date, sleep_hours, feeling FROM daily_log WHERE sleep_hours < 7", conn), "\n")

print("Average feeling by sleep hours (GROUP BY, ORDER BY):")
print(pd.read_sql("SELECT sleep_hours, AVG(feeling) AS avg_feeling FROM daily_log "
                  "GROUP BY sleep_hours ORDER BY sleep_hours ", conn))
conn.close()
