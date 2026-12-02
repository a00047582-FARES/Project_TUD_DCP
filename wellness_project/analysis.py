# Part 3: load the table into pandas, analyse it, make charts
import sqlite3
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

folder = Path(__file__).parent
conn = sqlite3.connect(folder / "wellness.db")
df = pd.read_sql("SELECT * FROM daily_log", conn, parse_dates=["date"])
conn.close()


def average_feeling(df):
    return df["feeling"].mean()


def correlation_with_feeling(df):
    return df[["sleep_hours", "water_ml", "activity_hours"]].corrwith(df["feeling"])


print("Average feeling:", round(average_feeling(df), 2))
print("Correlation with feeling:\n", correlation_with_feeling(df).round(2))

# Chart 1: feeling over time
plt.figure()
plt.plot(df["date"], df["feeling"], marker="o")
plt.title("Feeling over time")
plt.xlabel("Date")
plt.ylabel("Feeling (1-10)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(folder / "feeling_over_time.png")

# Chart 2: sleep vs feeling
plt.figure()
plt.scatter(df["sleep_hours"], df["feeling"])
plt.title("Sleep vs feeling")
plt.xlabel("Sleep (hours)")
plt.ylabel("Feeling (1-10)")
plt.tight_layout()
plt.savefig(folder / "sleep_vs_feeling.png")

plt.show()
