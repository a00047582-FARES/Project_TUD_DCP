# Wellness Tracker: sleep, water, activity and how I feel

**Name:** TODO &nbsp;|&nbsp; **Student number:** TODO &nbsp;|&nbsp; **Module / class:** TODO

A Python application built around a dataset I recorded by hand every day: how much I slept, how much water I drank, how long I was physically active, and how I felt overall. The data is stored in SQLite, analysed with pandas, charted with matplotlib and explored through a menu-driven app.

**The question I wanted to answer:** *do the things I do each day (sleep, water, exercise) go with how good I feel?*

---

## 1. Data collection

### How the data was collected

> TODO (write this in your own words, it is part of the marks): *When* in the day do you record each value? *Where* do you write it down first (notebook, notes app, ...)? Do you type it into the CSV the same day? Which rules did you decide on before you started (for example "sleep = hours between going to bed and getting up, to the nearest half hour")?

### Photos of me collecting the data

> TODO: add 2-3 photos of you collecting data (your notebook, your water bottle, the sleep-tracking note, ...), save them in the `images/` folder and replace the lines below.

```
![My notebook](images/notebook.jpg)
![My water bottle](images/water_bottle.jpg)
```

### Data dictionary

One row per day. The CSV is `data/wellness_data.csv`.

| Column | Type | Units / values | How I measure it |
|---|---|---|---|
| `date` | date (text) | `YYYY-MM-DD` | The calendar day the row describes. |
| `water_ml` | integer | millilitres, whole number (valid range 0-6000) | TODO: how do you measure it? (e.g. size of bottle x number of refills) |
| `feeling` | integer | 1 (very bad) to 10 (excellent) | My own rating of how I felt overall that day. TODO: say *when* you rate it and what 1, 5 and 10 mean to you. |
| `activity_hours` | decimal | hours, to the nearest 0.5 (valid range 0-12) | TODO: what counts as physical activity, and how do you time it? |
| `sleep_hours` | decimal | hours, to the nearest 0.5 (valid range 0-16) | TODO: how do you measure it? (e.g. time I went to bed and got up, from my own watch/phone, read and written down by me) |

Two more columns are added **by the code** when the data is loaded into the database. They are worked out from `date`, they are *not* hand-recorded:

| Column | Type | Values | How it is produced |
|---|---|---|---|
| `day_of_week` | text | Monday ... Sunday | calculated from `date` |
| `day_type` | text | `weekday` / `weekend` | Saturday and Sunday = `weekend` |

(The `sleep_band` category used in the analysis, *short* under 7 h, *medium* 7 to 7.9 h and *long* 8 h or more, is calculated in pandas and is not stored.)

### The dataset

- **21 rows**, one per day, **7 November 2026 to 27 November 2026**
- 5 recorded columns (4 measurements and a date) plus 2 derived category columns
- Daily commits of `data/wellness_data.csv` are my evidence of recording it over time, see the commit history.

---

## 2. Database and loading (`src/db.py`, `src/queries.py`)

`python src/db.py` reads the CSV and (re)builds the SQLite database `wellness.db` (table `daily_log`). The CSV is the source of truth. The database is rebuilt from it each time, so they never drift apart (`wellness.db` is in `.gitignore`).

```sql
CREATE TABLE daily_log (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    date           TEXT NOT NULL UNIQUE,
    water_ml       INTEGER CHECK (water_ml BETWEEN 0 AND 6000),
    feeling        INTEGER CHECK (feeling BETWEEN 1 AND 10),
    activity_hours REAL    CHECK (activity_hours BETWEEN 0 AND 12),
    sleep_hours    REAL    CHECK (sleep_hours BETWEEN 0 AND 16),
    day_of_week    TEXT NOT NULL,
    day_type       TEXT NOT NULL CHECK (day_type IN ('weekday', 'weekend'))
);
```

### Cleaning and validation while loading

| Problem found in the CSV | What the loader does |
|---|---|
| Date missing, not `YYYY-MM-DD`, or in the future | Row **rejected** and reported with its CSV line number |
| Same date twice | The second row is **rejected** |
| A value is missing or not a number (e.g. `2.5L`) | **Flagged**, stored as `NULL`; the rest of the row is kept |
| `water_ml` or `feeling` is not a whole number | **Flagged**, stored as `NULL` |
| A value outside its allowed range (e.g. feeling = 15) | **Flagged**, stored as `NULL` |
| Blank lines / missing trailing newline | Handled |

The CSV file itself is never modified by the loader, so the original hand-recorded value is always still there. I tested this with a deliberately messy CSV (missing values, `abc`, a duplicate date, a future date, a blank line). Every case was caught and reported. My real data loads with **no problems found**.

### SQL queries (`python src/queries.py` runs all ten)

They use `GROUP BY`, `ORDER BY`, `WHERE`, `AVG`, `COUNT`, `MIN/MAX` and `CASE`. Two examples:

```sql
-- Does the amount I sleep change how I feel?
SELECT CASE WHEN sleep_hours < 7 THEN 'short (under 7h)'
            WHEN sleep_hours < 8 THEN 'medium (7 to 7.9h)'
            ELSE 'long (8h or more)' END AS sleep_band,
       COUNT(*) AS days, ROUND(AVG(feeling), 2) AS avg_feeling
FROM daily_log
GROUP BY sleep_band
ORDER BY MIN(sleep_hours);
```

| sleep_band | days | avg_feeling |
|---|---|---|
| short (under 7h) | 6 | 5.83 |
| medium (7 to 7.9h) | 8 | 7.38 |
| long (8h or more) | 7 | 8.43 |

```sql
-- How many days did I sleep 8h+ AND feel 8 or higher?
SELECT COUNT(*) AS days FROM daily_log WHERE sleep_hours >= 8 AND feeling >= 8;   -- 7
```

---

## 3. Analysis and visualisation (`src/analysis.py`)

The table is loaded into pandas with `pd.read_sql("SELECT * FROM daily_log ORDER BY date", conn)`. The analysis functions are:

| Function | What it answers |
|---|---|
| `summary_stats` | mean, spread, min, max of each measure |
| `correlation_matrix` | how strongly each pair of measures moves together |
| `linear_fit` / `describe_fit` | slope, r and R² of feeling against sleep, water or activity |
| `group_summary` | averages for each category (day type, day of week, sleep band) |
| `best_and_worst_days` | the best and worst days and what they had in common |
| `rolling_feeling` | 7-day rolling average of feeling |
| `longest_streak` | longest run of consecutive "good" days (feeling 8 or more) |
| `split_compare` | feeling on days above vs below the median of a measure |

`python src/analysis.py` prints the full report and saves all charts in `charts/`.

### Charts

![All four measures over time](charts/daily_metrics.png)
![Feeling over time with a 7-day average](charts/feeling_trend.png)
![Sleep, water and activity against feeling](charts/relationships.png)
![Average feeling by sleep band](charts/by_sleep_band.png)
![Average feeling by day of the week](charts/by_day_of_week.png)
![How often each feeling score occurred](charts/feeling_distribution.png)
![Correlation heatmap](charts/correlation_heatmap.png)

### Findings

**1. The more I slept, the better I felt.** Days with under 7 hours of sleep averaged a feeling of **5.8** (6 days), 7 to 7.9 hours averaged **7.4** (8 days) and 8+ hours averaged **8.4** (7 days). Every one of the 7 days with 8+ hours of sleep was a day I rated 8 or higher. Across all 21 days, each extra hour of sleep went with about **+1.4 feeling points** (r = +0.86).

**2. Water had the strongest link of the three.** Water and feeling had r = **+0.90**; each extra 500 ml went with about **+1.8 points**. Days at or above the median of 2300 ml averaged a feeling of 8.2 (11 days), against 6.3 on days below it (10 days). The three days under 2000 ml were all low-feeling days (5, 6 and 6).

**3. Activity went with feeling too.** Days with an hour or more of activity averaged **7.9** (15 days) against **5.8** on days with less (6 days), r = +0.82.

**4. But I can't say which one matters most.** The measures move together: sleep and activity have r = **0.97**, and water is 0.84 to 0.86 with both. On a day when I slept well I also drank more and exercised more, so with 21 days I can't separate their effects, and correlation is not causation. Feeling is also a rating I gave myself, so it may be influenced by how I think I *should* feel after a good night.

**5. Best and worst days.** My best days (feeling 9 on 11, 18, 24 and 27 Nov) mostly came with 8 h sleep, 1.5 h activity and 2400-3000 ml of water. The worst day was **Sunday 8 Nov** (feeling 5), which was also my lowest day on all three other measures: 6 h sleep, 1800 ml water and no activity at all.

**6. Days of the week are too noisy to read much into.** Wednesday had the highest average feeling (8.7) and Sunday the lowest (6.3), but each weekday has only 3 observations. Weekdays averaged 7.4 against 7.0 at weekends (15 vs 6 days). The weekends actually had slightly *more* sleep and activity, so I wouldn't claim a weekday effect from this data.

**7. A small upward drift, no long streaks.** My first week (7-13 Nov) averaged a feeling of 6.9 and my last week (21-27 Nov) averaged 7.7, with the 7-day average staying in between. The most I managed in a row at 8+ was 2 days (17-18 Nov). Scores only ever fell between 5 and 9 (most common: 7, on 6 days). I never gave a 10 or anything below 5.

**Limitations:** 21 days is a small sample, one person, one season; self-rated feeling is subjective; and the variables are tangled together (see point 4). Next time I would record a hand-observed category such as weather or where I studied, to see whether anything else explains the good and bad days.

---

## 4. Interactive app (`src/app.py`)

```
python src/app.py
```

A menu-driven explorer:

| Option | What it does |
|---|---|
| 1 Dataset overview | Row count, date range, averages, latest days |
| 2 View rows | All rows, or just the most recent N |
| 3 Ready-made SQL questions | Pick one of the 10 queries, see the SQL and the result |
| 4 Write my own SQL | Type any `SELECT`. The connection is **read-only**, so the data can't be damaged |
| 5 Analysis | Pick any of the pandas reports (correlations, day of week, best/worst days, ...) |
| 6 Charts | Open any chart in a window, or save them all as PNGs |
| **7 Add a day's record** | Enter today's values. Each is validated as you type; the row is appended to the CSV and the database is rebuilt |
| 8 Rebuild the database | Re-read the CSV and show the validation report |

Option 7 refuses duplicate dates, future dates and out-of-range values, and asks me to confirm if the date isn't today (the data must be recorded on the day). After saving it reminds me to commit the CSV.

---

## 5. Running the project

Requires Python 3.9+.

```bash
git clone <this repo's URL>
cd wellness-tracker
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/app.py                # the interactive app (builds the database on first run)
python src/db.py                 # rebuild the database and show the validation report
python src/queries.py            # run all the SQL queries
python src/analysis.py           # print the analysis report and regenerate charts/
```

### Project structure

```
wellness-tracker/
├── README.md
├── requirements.txt
├── data/
│   └── wellness_data.csv     # the hand-recorded data (committed every day)
├── images/                   # photos of me collecting data
├── charts/                   # generated PNG charts
└── src/
    ├── db.py                 # CSV -> SQLite, cleaning, validation, adding a row
    ├── queries.py            # SQL questions
    ├── analysis.py           # pandas analysis + matplotlib charts
    └── app.py                # menu-driven explorer
```

### Demo plan (in class)

1. Show the notebook / how I record a day, then the CSV and its commit history.
2. `python src/app.py`: overview, then a ready-made SQL query and one of my own.
3. Analysis: correlations and the sleep-band comparison, then open the `relationships` chart.
4. Add today's row through option 7 and show the database and CSV update.

---

## 6. Use of AI

- **The data (Category 1: no AI).** Every value in `data/wellness_data.csv` was measured, counted or rated by me. No data was downloaded, exported, synthetic or AI-generated. TODO: confirm this is true for you before you submit.
- **The code (Category 2).** I used an AI assistant (Claude) to help write and structure the Python code and this README. I ran, tested and understand the code, and the findings come from the output of my own data.
