# Wellness Tracker: sleep, water, activity and how I feel

**Name:** Fares Elsayed  **Student number:** A00047582

I recorded four things by hand every day for 21 days (7-27 Nov 2026): water drunk, how I felt, time spent active, and hours slept. I wanted to find out whether sleep, water and exercise go with how good I feel.

## Data dictionary (`data/wellness_data.csv`)

| Column | Type | Units | How I measure it |
|---|---|---|---|
| date | date | YYYY-MM-DD | the day the row describes |
| water_ml | whole number | millilitres | TODO |
| feeling | whole number | 1 (bad) to 10 (great) | my own rating of the day. TODO: when do you rate it? |
| activity_hours | decimal | hours | TODO |
| sleep_hours | decimal | hours | TODO |


## How to run

```
pip install pandas matplotlib
python load_db.py     # Part 2: CSV -> database, validation, SQL queries
python analysis.py    # Part 3: pandas analysis + charts

```

## Part 2: database and loading (`load_db.py`)

- Reads the CSV with pandas and converts types (bad dates or numbers become missing values).
- Validates: counts missing values, warns about values out of range (e.g. feeling outside 1-10), drops duplicate dates.
- Saves the table `daily_log` into SQLite (`wellness.db`).
- Runs four SQL queries using `COUNT`, `AVG`, `GROUP BY`, `ORDER BY` and `WHERE`.

## Part 3: analysis and charts (`analysis.py`)

Loads the table with `pd.read_sql("SELECT * FROM daily_log", conn)` and has three functions: `averages`, `correlations_with_feeling` and `best_and_worst`. It makes three charts:

![feeling over time](feeling_over_time.png)
![weekday vs weekend](weekday_vs_weekend.png)
![sleep vs feeling](sleep_vs_feeling.png)

## Findings

- **Sleep matters most clearly.** Days with under 7 hours of sleep averaged a feeling of 5.8, 7 to 7.9 hours averaged 7.4, and 8+ hours averaged 8.4.
- **Water and activity also go with feeling.** Correlation with feeling: water 0.90, sleep 0.86, activity 0.82.
- **Best vs worst day.** Best: 11 Nov (feeling 9, 8 h sleep, 2600 ml, 1.5 h activity). Worst: 8 Nov (feeling 5, 6 h sleep, 1800 ml, no activity).
- **Limits:** only 21 days, my own ratings, and sleep, water and activity all rise together, so I can't say which one causes the better feeling.

## Use of AI

The data is all hand-recorded by me (no AI). I used an AI assistant (Claude) to help me write the code in a better way and point out where it can be improved.
