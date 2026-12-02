"""
queries.py - Part 2: SQL questions I can ask the database.

Each entry is (question, SQL). They use GROUP BY, ORDER BY, WHERE, AVG, COUNT, MIN/MAX and CASE.
Run them all with:   python src/queries.py
"""

import pandas as pd

import db

QUERIES = [
    (
        "How many days have I recorded, and over what period?",
        """SELECT COUNT(*) AS days_recorded,
       MIN(date) AS first_day,
       MAX(date) AS last_day
FROM daily_log;""",
    ),
    (
        "What are my overall averages?",
        """SELECT ROUND(AVG(water_ml), 0)       AS avg_water_ml,
       ROUND(AVG(feeling), 2)        AS avg_feeling,
       ROUND(AVG(activity_hours), 2) AS avg_activity_hours,
       ROUND(AVG(sleep_hours), 2)    AS avg_sleep_hours
FROM daily_log;""",
    ),
    (
        "Weekdays vs weekends: how do they compare?",
        """SELECT day_type,
       COUNT(*)                      AS days,
       ROUND(AVG(feeling), 2)        AS avg_feeling,
       ROUND(AVG(sleep_hours), 2)    AS avg_sleep_hours,
       ROUND(AVG(activity_hours), 2) AS avg_activity_hours,
       ROUND(AVG(water_ml), 0)       AS avg_water_ml
FROM daily_log
GROUP BY day_type
ORDER BY avg_feeling DESC;""",
    ),
    (
        "Which day of the week do I feel best on?",
        """SELECT day_of_week,
       COUNT(*)               AS days,
       ROUND(AVG(feeling), 2) AS avg_feeling
FROM daily_log
GROUP BY day_of_week
ORDER BY avg_feeling DESC;""",
    ),
    (
        "What were my five best days?",
        """SELECT date, day_of_week, feeling, sleep_hours, water_ml, activity_hours
FROM daily_log
ORDER BY feeling DESC, sleep_hours DESC
LIMIT 5;""",
    ),
    (
        "What were my five worst days?",
        """SELECT date, day_of_week, feeling, sleep_hours, water_ml, activity_hours
FROM daily_log
ORDER BY feeling ASC, sleep_hours ASC
LIMIT 5;""",
    ),
    (
        "Does the amount I sleep change how I feel?",
        """SELECT CASE
           WHEN sleep_hours < 7 THEN 'short (under 7h)'
           WHEN sleep_hours < 8 THEN 'medium (7 to 7.9h)'
           ELSE 'long (8h or more)'
       END AS sleep_band,
       COUNT(*)               AS days,
       ROUND(AVG(feeling), 2) AS avg_feeling
FROM daily_log
GROUP BY sleep_band
ORDER BY MIN(sleep_hours);""",
    ),
    (
        "Which days did I drink less than 2000 ml of water?",
        """SELECT date, day_of_week, water_ml, feeling
FROM daily_log
WHERE water_ml < 2000
ORDER BY date;""",
    ),
    (
        "Do days with 1 hour+ of activity feel better?",
        """SELECT CASE WHEN activity_hours >= 1 THEN '1 hour or more' ELSE 'under 1 hour' END AS activity,
       COUNT(*)               AS days,
       ROUND(AVG(feeling), 2) AS avg_feeling
FROM daily_log
GROUP BY activity
ORDER BY avg_feeling DESC;""",
    ),
    (
        "How many days did I sleep 8h+ AND feel 8 or higher?",
        """SELECT COUNT(*) AS days
FROM daily_log
WHERE sleep_hours >= 8
  AND feeling >= 8;""",
    ),
]


def run_query(conn, sql):
    """Run SQL and return the result as a pandas DataFrame."""
    return pd.read_sql_query(sql, conn)


if __name__ == "__main__":
    db.ensure_db()
    connection = db.connect(read_only=True)
    try:
        for number, (question, sql) in enumerate(QUERIES, start=1):
            print(f"\n--- Q{number}: {question}\n{sql}\n")
            print(run_query(connection, sql).to_string(index=False))
    finally:
        connection.close()
