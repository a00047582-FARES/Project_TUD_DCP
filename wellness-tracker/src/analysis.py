"""
analysis.py - Part 3: pandas analysis functions and matplotlib charts.

Run directly to print the full analysis report and save every chart into charts/:
    python src/analysis.py
"""

import functools
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

import db

CHARTS_DIR = db.ROOT / "charts"

NUMERIC = ["water_ml", "feeling", "activity_hours", "sleep_hours"]
LABELS = {
    "water_ml": "Water (ml)",
    "feeling": "Overall feeling (1-10)",
    "activity_hours": "Physical activity (hours)",
    "sleep_hours": "Sleep (hours)",
}
SHORT_LABELS = {"water_ml": "Water", "feeling": "Feeling", "activity_hours": "Activity", "sleep_hours": "Sleep"}
# How much of each driver to quote a slope for, so the numbers are easy to read.
UNIT_STEP = {"water_ml": (500, "500 ml"), "activity_hours": (1, "hour"), "sleep_hours": (1, "hour")}

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SLEEP_BANDS = ["short (<7h)", "medium (7-7.9h)", "long (8h+)"]


# ===================================================================== data loading

def load_dataframe(conn):
    """Load the whole table into pandas and add the sleep_band category."""
    df = pd.read_sql(f"SELECT * FROM {db.TABLE} ORDER BY date", conn, parse_dates=["date"])
    df["day_of_week"] = pd.Categorical(df["day_of_week"], categories=DAY_ORDER, ordered=True)
    df["sleep_band"] = pd.cut(df["sleep_hours"], bins=[0, 7, 8, 24], labels=SLEEP_BANDS, right=False)
    return df


# ===================================================================== analysis functions

def summary_stats(df):
    """count / mean / std / min / quartiles / max for each measured column."""
    return df[NUMERIC].describe().T.round(2)


def correlation_matrix(df):
    """Pearson correlation between every pair of measured columns."""
    return df[NUMERIC].corr().round(2)


def linear_fit(df, x, y="feeling"):
    """Straight-line fit of y on x. Returns slope, intercept, r, r^2 and n (None if not enough data)."""
    pair = df[[x, y]].dropna()
    if len(pair) < 3 or pair[x].nunique() < 2:
        return None
    slope, intercept = np.polyfit(pair[x], pair[y], 1)
    r = pair[x].corr(pair[y])
    return {"x": x, "slope": slope, "intercept": intercept, "r": r, "r_squared": r ** 2, "n": len(pair)}


def describe_fit(fit):
    if fit is None:
        return "Not enough data for a fit."
    step, step_name = UNIT_STEP[fit["x"]]
    change = fit["slope"] * step
    return (f"{LABELS[fit['x']]}: r = {fit['r']:+.2f} (R^2 = {fit['r_squared']:.2f}, n = {fit['n']}). "
            f"Each extra {step_name} goes with {change:+.2f} feeling points on average.")


def group_summary(df, by):
    """Average of every measure for each category of `by`, plus how many days are in the group."""
    groups = df.groupby(by, observed=True)
    out = groups[NUMERIC].mean().round(2)
    out.insert(0, "days", groups.size())
    return out


def best_and_worst_days(df, n=3):
    columns = ["date", "day_of_week", "feeling", "sleep_hours", "water_ml", "activity_hours"]
    best = df.sort_values(["feeling", "sleep_hours"], ascending=False).head(n)[columns]
    worst = df.sort_values(["feeling", "sleep_hours"], ascending=True).head(n)[columns]
    return best, worst


def rolling_feeling(df, window=7):
    """Rolling average of feeling over `window` calendar days (needs a full window of data)."""
    series = df.set_index("date")["feeling"]
    return series.rolling(f"{window}D", min_periods=window).mean()


def longest_streak(df, column="feeling", threshold=8):
    """Longest run of consecutive calendar days with column >= threshold. Returns (length, last_day)."""
    best, best_end = 0, None
    streak, previous = 0, None
    for day, value in zip(df["date"], df[column]):
        if pd.notna(value) and value >= threshold:
            streak = streak + 1 if previous is not None and (day - previous).days == 1 else 1
            previous = day
            if streak > best:
                best, best_end = streak, day
        else:
            streak, previous = 0, None
    return best, best_end


def split_compare(df, column):
    """Average feeling on days at/above the median of `column` versus below it."""
    cut = df[column].median()
    high = df.loc[df[column] >= cut, "feeling"]
    low = df.loc[df[column] < cut, "feeling"]
    return {"column": column, "cut": cut, "high_n": len(high), "high_mean": high.mean(),
            "low_n": len(low), "low_mean": low.mean()}


# ===================================================================== text reports

def _day(ts):
    return f"{ts.day} {ts.strftime('%b %Y')}"


def _table(frame):
    out = frame.copy()
    if "date" in out.columns:
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out.to_string(index="date" not in out.columns)


def report_overview(df):
    return (f"{len(df)} days recorded, {_day(df['date'].min())} to {_day(df['date'].max())}\n"
            f"Average water:    {df['water_ml'].mean():.0f} ml\n"
            f"Average feeling:  {df['feeling'].mean():.2f} / 10\n"
            f"Average activity: {df['activity_hours'].mean():.2f} hours\n"
            f"Average sleep:    {df['sleep_hours'].mean():.2f} hours")


def report_stats(df):
    return _table(summary_stats(df))


def report_correlations(df):
    corr = correlation_matrix(df)
    ranked = corr["feeling"].drop("feeling").sort_values(key=abs, ascending=False)
    lines = [corr.to_string(), "", "Strongest links with feeling:"]
    lines += [f"  {LABELS[name]:<28} r = {value:+.2f}" for name, value in ranked.items()]
    return "\n".join(lines)


def report_drivers(df):
    return "\n".join(describe_fit(linear_fit(df, col)) for col in ["sleep_hours", "water_ml", "activity_hours"])


def report_day_type(df):
    return _table(group_summary(df, "day_type"))


def report_day_of_week(df):
    return _table(group_summary(df, "day_of_week"))


def report_sleep_band(df):
    return _table(group_summary(df, "sleep_band"))


def report_best_worst(df):
    best, worst = best_and_worst_days(df)
    return "Best days:\n" + _table(best) + "\n\nWorst days:\n" + _table(worst)


def report_streak(df):
    length, end = longest_streak(df, "feeling", 8)
    if length == 0:
        return "No days with feeling of 8 or more."
    start = end - pd.Timedelta(days=length - 1)
    return f"Longest run of days with feeling >= 8: {length} day(s), ending {_day(end)} (started {_day(start)})."


def report_split(df):
    lines = []
    for col in ["sleep_hours", "water_ml", "activity_hours"]:
        s = split_compare(df, col)
        lines.append(f"{LABELS[col]} (median {s['cut']:g}): "
                     f"{s['high_n']} days at/above -> avg feeling {s['high_mean']:.2f}; "
                     f"{s['low_n']} days below -> avg feeling {s['low_mean']:.2f}")
    return "\n".join(lines)


# key -> (menu title, function(df) -> text)
REPORTS = {
    "overview": ("Overview and averages", report_overview),
    "stats": ("Summary statistics (describe)", report_stats),
    "correlations": ("Correlations between measures", report_correlations),
    "drivers": ("What goes with feeling? (straight-line fits)", report_drivers),
    "day_type": ("Weekdays vs weekends", report_day_type),
    "day_of_week": ("Averages by day of the week", report_day_of_week),
    "sleep_band": ("Averages by sleep band", report_sleep_band),
    "best_worst": ("Best and worst days", report_best_worst),
    "streak": ("Longest good-feeling streak", report_streak),
    "split": ("Above vs below the median", report_split),
}


# ===================================================================== charts
# Colours: blue is the main series, orange the second. Ink/grid greys keep the chrome quiet.

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2 = "#191919", "#666666"
GRID, BASELINE, SURFACE = "#e7e7e7", "#c2c2c2", "#ffffff"

RC = {
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": BASELINE, "axes.linewidth": 1.0,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.major.size": 3, "ytick.major.size": 0,
    "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "font.family": "sans-serif", "font.size": 10,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 10,
    "legend.frameon": False,
}


def _styled(func):
    @functools.wraps(func)
    def wrapper(df):
        with plt.rc_context(RC):
            return func(df)
    return wrapper


def _period(df):
    return f"{_day(df['date'].min())} - {_day(df['date'].max())}"


def _format_dates(ax, interval=2):
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))


def _bar_figure(values, labels, title, ylabel, figsize=(8, 4.5)):
    fig, ax = plt.subplots(figsize=figsize)
    positions = np.arange(len(values))
    ax.bar(positions, values, width=0.55, color=BLUE)
    for position, value in zip(positions, values):
        ax.text(position, value + 0.15, f"{value:.1f}", ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_xticks(positions, labels)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 10)
    ax.set_yticks(range(0, 11, 2))
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.axhline(0, color=BASELINE, lw=1)
    fig.tight_layout()
    return fig


@_styled
def chart_daily_metrics(df):
    columns = ["feeling", "sleep_hours", "water_ml", "activity_hours"]
    fig, axes = plt.subplots(len(columns), 1, figsize=(9, 8.5), sharex=True)
    for ax, column in zip(axes, columns):
        ax.plot(df["date"], df[column], color=BLUE, lw=2, marker="o", ms=6, mec=SURFACE, mew=1.2,
                clip_on=False, zorder=3)  # draw over the axis line so a point at 0 hours isn't cut in half
        ax.set_title(LABELS[column], fontsize=10, fontweight="normal", color=INK2, pad=6)
        ax.margins(y=0.2)
    axes[0].set_ylim(0, 10)
    axes[-1].set_ylim(bottom=0)
    _format_dates(axes[-1])
    fig.suptitle(f"Every value I recorded, day by day ({_period(df)})", x=0.01, ha="left",
                 fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    return fig


@_styled
def chart_feeling_trend(df):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(df["date"], df["feeling"], color=BLUE, lw=2, marker="o", ms=6, mec=SURFACE, mew=1.2,
            label="Daily feeling")
    average = rolling_feeling(df).dropna()
    if not average.empty:
        ax.plot(average.index, average.values, color=ORANGE, lw=2.5, label="7-day average")
        ax.annotate(f"{average.iloc[-1]:.1f}", (average.index[-1], average.iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.margins(x=0.05)
    ax.set_ylim(0, 10)
    ax.set_yticks(range(0, 11, 2))
    ax.set_ylabel(LABELS["feeling"])
    _format_dates(ax)
    ax.set_title(f"How I felt, with a 7-day average ({_period(df)})")
    ax.legend(loc="lower right", ncol=2)
    fig.tight_layout()
    return fig


@_styled
def chart_by_day_of_week(df):
    summary = group_summary(df, "day_of_week")
    labels = [f"{day[:3]}\n(n={int(n)})" for day, n in zip(summary.index, summary["days"])]
    return _bar_figure(summary["feeling"], labels, "Average feeling by day of the week",
                       "Average feeling (1-10)")


@_styled
def chart_by_sleep_band(df):
    summary = group_summary(df, "sleep_band")
    labels = [f"{band}\n(n={int(n)})" for band, n in zip(summary.index, summary["days"])]
    return _bar_figure(summary["feeling"], labels, "Average feeling by how long I slept",
                       "Average feeling (1-10)", figsize=(7, 4.5))


@_styled
def chart_feeling_distribution(df):
    counts = df["feeling"].value_counts().reindex(range(1, 11), fill_value=0)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(counts.index, counts.values, width=0.6, color=BLUE)
    for score, count in counts.items():
        if count:
            ax.text(score, count + 0.1, str(count), ha="center", va="bottom", fontsize=10, color=INK)
    mean = df["feeling"].mean()
    top = counts.max() * 1.3
    ax.axvline(mean, color=INK2, lw=1.5, ls="--")
    ax.text(mean + 0.12, top * 0.97, f"mean {mean:.1f}", color=INK2, va="top", fontsize=10)
    ax.set_xticks(range(1, 11))
    ax.set_xlim(0.4, 10.6)
    ax.set_ylim(0, top)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.tick_params(axis="x", length=0)
    ax.set_xlabel(LABELS["feeling"])
    ax.set_ylabel("Number of days")
    ax.set_title("How often each feeling score occurred")
    ax.axhline(0, color=BASELINE, lw=1)
    fig.tight_layout()
    return fig


@_styled
def chart_relationships(df):
    drivers = ["sleep_hours", "water_ml", "activity_hours"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.8), sharey=True)
    for ax, column in zip(axes, drivers):
        ax.grid(True, axis="both")
        ax.scatter(df[column], df["feeling"], s=55, color=BLUE, edgecolor=SURFACE, linewidth=1.3, zorder=3)
        fit = linear_fit(df, column)
        if fit:
            xs = np.array([df[column].min(), df[column].max()])
            ax.plot(xs, fit["intercept"] + fit["slope"] * xs, color=INK2, lw=1.8, ls="--", zorder=2)
            ax.set_title(f"r = {fit['r']:+.2f}")
        ax.set_xlabel(LABELS[column])
        ax.margins(x=0.08)
    axes[0].set_ylabel(LABELS["feeling"])
    axes[0].set_ylim(4, 10)
    handles = [
        Line2D([0], [0], marker="o", ls="", color=BLUE, mec=SURFACE, mew=1.3, ms=8, label="One day"),
        Line2D([0], [0], color=INK2, ls="--", lw=1.8, label="Straight-line trend"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2)
    fig.suptitle("What goes with feeling better?", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    return fig


@_styled
def chart_correlation_heatmap(df):
    corr = df[NUMERIC].corr()
    names = [SHORT_LABELS[c] for c in NUMERIC]
    # Diverging: red (negative) <-> grey (zero) <-> blue (positive).
    cmap = LinearSegmentedColormap.from_list("diverging", ["#ec4647", "#efefef", BLUE])
    fig, ax = plt.subplots(figsize=(6.2, 5))
    image = ax.imshow(corr.values, cmap=cmap, vmin=-1, vmax=1)
    ax.grid(False)
    ax.set_xticks(range(len(names)), names)
    ax.set_yticks(range(len(names)), names)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=11, color=INK)
    colorbar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    colorbar.set_label("correlation (r)", color=INK2)
    colorbar.outline.set_visible(False)
    ax.set_title("How the four measures move together")
    fig.tight_layout()
    return fig


# key -> (title, function(df) -> Figure)
CHARTS = {
    "daily_metrics": ("All four measures over time", chart_daily_metrics),
    "feeling_trend": ("Feeling over time + 7-day average", chart_feeling_trend),
    "by_day_of_week": ("Average feeling by day of the week", chart_by_day_of_week),
    "by_sleep_band": ("Average feeling by sleep band", chart_by_sleep_band),
    "feeling_distribution": ("Distribution of feeling scores", chart_feeling_distribution),
    "relationships": ("Sleep / water / activity vs feeling", chart_relationships),
    "correlation_heatmap": ("Correlation heatmap", chart_correlation_heatmap),
}


def make_chart(name, df, save_dir=CHARTS_DIR, show=False):
    """Draw one chart. Saves a PNG when save_dir is given, opens a window when show=True."""
    _, draw = CHARTS[name]
    fig = draw(df)
    path = None
    if save_dir is not None:
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        path = Path(save_dir) / f"{name}.png"
        fig.savefig(path, dpi=150)
    if show:
        plt.show()
    plt.close(fig)
    return path


def save_all_charts(df, save_dir=CHARTS_DIR):
    return [make_chart(name, df, save_dir) for name in CHARTS]


if __name__ == "__main__":
    db.ensure_db()
    connection = db.connect()
    try:
        frame = load_dataframe(connection)
    finally:
        connection.close()
    for key, (title, report) in REPORTS.items():
        print(f"\n=== {title} ===\n{report(frame)}")
    for saved in save_all_charts(frame):
        print(f"Saved {saved}")
