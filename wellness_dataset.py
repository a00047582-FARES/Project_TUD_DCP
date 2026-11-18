import pandas as pd

data = {
    "Date": [
        "2026-11-07",
        "2026-11-08",
        "2026-11-09",
        "2026-11-10",
        "2026-11-11",
        "2026-11-12",
        "2026-11-13",
        "2026-11-14",
        "2026-11-15",
        "2026-11-16",
        "2026-11-17",
        "2026-11-18"
    ],
    "Water (ml)": [
        2100, 1800, 2400, 2000, 2600,
        2200, 1900, 2500, 2300, 2100,
        2700, 2400
    ],
    "Overall Feeling (1-10)": [
        7, 5, 8, 6, 9,
        7, 6, 8, 7, 6,
        8, 9
    ],
    "Physical Activity (hours)": [
        1.0, 0.0, 1.5, 0.5, 1.5,
        1.0, 0.5, 2.0, 1.0, 0.5,
        1.5, 1.0
    ],
    "Sleep (hours)": [
        7.5, 6.0, 8.0, 6.5, 8.0,
        7.0, 6.5, 8.5, 7.5, 6.5,
        8.0, 7.5
    ]
}

df = pd.DataFrame(data)

print(df.to_string(index=False))

# Work out how wide each column needs to be
widths = [max(len(str(v)) for v in [col] + df[col].astype(str).tolist()) for col in df.columns]

# Build aligned rows (header + data)
rows = [list(df.columns)] + df.astype(str).values.tolist()
lines = ["| ".join(v.ljust(w) for v, w in zip(row, widths)) for row in rows]

# Save as a neatly aligned CSV
with open("wellness_dataset.csv", "w") as f:
    f.write("\n".join(lines))

print("\nSaved as wellness_dataset.csv")