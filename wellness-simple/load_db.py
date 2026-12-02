"""Part 2: load my CSV into a SQLite database, check it, and ask it questions with SQL."""
import sqlite3
import pandas as pd

CSV = "data/wellness_data.csv"
DB = "wellness.db"

# ---------- load and clean ----------
df = pd.read_csv(CSV)

df["date"] = pd.to_datetime(df["date"], errors="coerce")           # bad dates become NaT
for col in ["water_ml", "feeling", "activity_hours", "sleep_hours"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")               # bad numbers become NaN

# ---------- validate ----------
ranges = {"water_ml": (0, 6000), "feeling": (1, 10), "activity_hours": (0, 12), "sleep_hours": (0, 16)}
print("Missing values:\n", df.isna().sum(), "\n")
for col, (low, high) in ranges.items():
    bad = df[(df[col] < low) | (df[col] > high)]
    if not bad.empty:
        print(f"WARNING: {col} out of range {low}-{high}:\n{bad}\n")

df = df.dropna(subset=["date"]).drop_duplicates(subset="date")
df["date"] = df["date"].dt.strftime("%Y-%m-%d")

# ---------- save to the database ----------
conn = sqlite3.connect(DB)
df.to_sql("daily_log", conn, if_exists="replace", index=False)
print(f"Loaded {len(df)} rows into {DB}\n")

# ---------- SQL queries ----------
queries = {
    "Number of days and overall averages":
        "SELECT COUNT(*) AS days, ROUND(AVG(sleep_hours),2) AS avg_sleep, "
        "ROUND(AVG(water_ml)) AS avg_water, ROUND(AVG(feeling),2) AS avg_feeling FROM daily_log",
    "Average feeling by sleep length":
        "SELECT CASE WHEN sleep_hours < 7 THEN 'under 7h' WHEN sleep_hours < 8 THEN '7-7.9h' "
        "ELSE '8h or more' END AS sleep, COUNT(*) AS days, ROUND(AVG(feeling),2) AS avg_feeling "
        "FROM daily_log GROUP BY sleep ORDER BY MIN(sleep_hours)",
    "Five best days":
        "SELECT date, feeling, sleep_hours, water_ml FROM daily_log ORDER BY feeling DESC, sleep_hours DESC LIMIT 5",
    "Days with less than 2000 ml of water":
        "SELECT date, water_ml, feeling FROM daily_log WHERE water_ml < 2000 ORDER BY date",
}
for title, sql in queries.items():
    print("---", title)
    print(pd.read_sql(sql, conn).to_string(index=False), "\n")

conn.close()
