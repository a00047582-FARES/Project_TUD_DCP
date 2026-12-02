# Wellness Tracker

**Name:** fares elsayed  **Student number:** A00047582

I recorded sleep, water, activity and how I felt by hand every day for 21 days (7-27 Nov 2026) to see whether sleep, water and exercise go with how good I feel.


## Data dictionary (`data/wellness_data.csv`)

| Column | Type | Units | How I measure it |
|---|---|---|---|
| date | date | YYYY-MM-DD | the day of the row |
| water_ml | whole number | millilitres | 
| feeling | whole number | 1 (bad) to 10 (great) |
| activity_hours | decimal | hours |
| sleep_hours | decimal | hours |

## How to run

```
pip install pandas matplotlib
python load_db.py    # Part 2: CSV -> database + SQL queries
python analysis.py   # Part 3: pandas analysis + charts
python app.py        # Part 4: menu
```

## Part 2: database (`load_db.py`)
Reads the CSV, checks for missing values and feeling outside 1-10, saves it to SQLite (`wellness.db`) and runs three SQL queries (COUNT/AVG, WHERE, GROUP BY + ORDER BY).

## Part 3: analysis (`analysis.py`)
Loads the table into pandas with `pd.read_sql`, has two functions (`average_feeling`, `correlation_with_feeling`) and two charts:

![feeling over time](feeling_over_time.png)
![sleep vs feeling](sleep_vs_feeling.png)

### Findings
- My average feeling was 7.29 out of 10.
- Feeling goes up with sleep (correlation 0.86), water (0.90) and activity (0.82).
- All 6 days with under 7 hours of sleep were my lowest-feeling days (a feeling of 5 or 6).
- Only 21 days and my own ratings, and the three measures rise together, so I can't say which one causes the better feeling.

## Part 4: menu (`app.py`)
A menu with 3 options: 1. average feeling, 2. best day of the week, 3. quit.

## Use of AI
The data is hand-recorded by me (no AI). An AI assistant (Claude) assisted me in making the code look better and more effecient.
