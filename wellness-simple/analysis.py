"""Part 3: load the table into pandas, analyse it, and make charts."""
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

conn = sqlite3.connect("wellness.db")
df = pd.read_sql("SELECT * FROM daily_log", conn, parse_dates=["date"])
conn.close()


# ---------- analysis functions ----------
def averages(df):
    """Average of every measured column."""
    return df[["water_ml", "feeling", "activity_hours", "sleep_hours"]].mean().round(2)


def correlations_with_feeling(df):
    """How strongly each measure moves with feeling (+1 = together, 0 = unrelated)."""
    return df[["water_ml", "activity_hours", "sleep_hours"]].corrwith(df["feeling"]).round(2)


def best_and_worst(df):
    """The best and worst day by feeling."""
    return df.loc[[df["feeling"].idxmax(), df["feeling"].idxmin()]]


print("Averages:\n", averages(df), "\n")
print("Correlation with feeling:\n", correlations_with_feeling(df), "\n")
print("Best and worst day:\n", best_and_worst(df).to_string(index=False))

# ---------- charts ----------
# 1. values over time
plt.figure(figsize=(9, 4))
plt.plot(df["date"], df["feeling"], marker="o")
plt.title("How I felt each day")
plt.xlabel("Date")
plt.ylabel("Feeling (1-10)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("feeling_over_time.png")

# 2. comparison between categories (weekday vs weekend)
df["day_type"] = df["date"].dt.dayofweek.map(lambda d: "weekend" if d >= 5 else "weekday")
df.groupby("day_type")["feeling"].mean().plot(kind="bar", figsize=(5, 4), rot=0)
plt.title("Average feeling: weekday vs weekend")
plt.ylabel("Feeling (1-10)")
plt.tight_layout()
plt.savefig("weekday_vs_weekend.png")

# 3. relationship between two columns
plt.figure(figsize=(5, 4))
plt.scatter(df["sleep_hours"], df["feeling"])
plt.title("Sleep vs feeling")
plt.xlabel("Sleep (hours)")
plt.ylabel("Feeling (1-10)")
plt.tight_layout()
plt.savefig("sleep_vs_feeling.png")

plt.show()
