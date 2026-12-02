# Part 4: a very small menu
import sqlite3
from pathlib import Path
import pandas as pd

folder = Path(__file__).parent

while True:
    print("\n1. Average feeling")
    print("2. Best day of the week")
    print("3. Quit")
    choice = input("Choose: ")

    if choice == "3":
        break

    conn = sqlite3.connect(folder / "wellness.db")
    df = pd.read_sql("SELECT * FROM daily_log", conn, parse_dates=["date"])
    conn.close()

    if choice == "1":
        print("Average feeling:", round(df["feeling"].mean(), 2))
    elif choice == "2":
        by_day = df.groupby(df["date"].dt.day_name())["feeling"].mean()
        print("Best day of the week:", by_day.idxmax(), "(average feeling", round(by_day.max(), 2), ")")
    else:
        print("Please type 1, 2 or 3")
