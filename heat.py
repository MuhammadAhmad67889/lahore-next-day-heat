"""Lahore next-day heat: dumb baselines first, then a small lag model.

Every feature for a target day uses only days before it. That rule is the
whole point: weather data makes leakage easy, because tomorrow's row sits
right next to today's in the file.
"""

import csv
import math
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "lahore_daily.csv"


def load_days(path=DATA_FILE):
    days = []
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            days.append(
                {
                    "date": date.fromisoformat(row["date"]),
                    "max": float(row["temp_max_c"]),
                    "min": float(row["temp_min_c"]),
                    "mean": float(row["temp_mean_c"]),
                }
            )
    days.sort(key=lambda day: day["date"])
    return days


def features_for(days, index):
    """Features to predict days[index], from earlier days only."""
    target = days[index]["date"]
    day_of_year = target.timetuple().tm_yday
    last_week = days[index - 7 : index]
    return [
        1.0,
        days[index - 1]["max"],
        days[index - 2]["max"],
        sum(day["max"] for day in last_week) / 7,
        days[index - 1]["min"],
        math.sin(2 * math.pi * day_of_year / 365.25),
        math.cos(2 * math.pi * day_of_year / 365.25),
    ]


def solve_linear_system(matrix, values):
    size = len(values)
    rows = [row[:] + [values[i]] for i, row in enumerate(matrix)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda r: abs(rows[r][column]))
        rows[column], rows[pivot] = rows[pivot], rows[column]
        scale = rows[column][column]
        rows[column] = [value / scale for value in rows[column]]
        for other in range(size):
            if other != column and rows[other][column]:
                factor = rows[other][column]
                rows[other] = [
                    value - factor * pivot_value
                    for value, pivot_value in zip(rows[other], rows[column])
                ]
    return [rows[i][-1] for i in range(size)]


def fit_ridge(days, indexes, penalty=1.0):
    inputs = [features_for(days, i) for i in indexes]
    targets = [days[i]["max"] for i in indexes]
    width = len(inputs[0])
    matrix = [
        [
            sum(row[a] * row[b] for row in inputs)
            + (penalty if a == b and a > 0 else 0)
            for b in range(width)
        ]
        for a in range(width)
    ]
    values = [
        sum(row[a] * target for row, target in zip(inputs, targets))
        for a in range(width)
    ]
    return solve_linear_system(matrix, values)


def predict(weights, features):
    return sum(weight * value for weight, value in zip(weights, features))


def mean_absolute_error(pairs):
    return sum(abs(predicted - actual) for predicted, actual in pairs) / len(pairs)


def backtest_year(days, year):
    """Train on every year before `year`, then score that year day by day."""
    train = [i for i in range(7, len(days)) if days[i]["date"].year < year]
    test = [i for i in range(7, len(days)) if days[i]["date"].year == year]
    weights = fit_ridge(days, train)

    methods = {"persistence": [], "seven_day_mean": [], "lag_ridge": []}
    for i in test:
        actual = days[i]["max"]
        methods["persistence"].append((days[i - 1]["max"], actual))
        week = days[i - 7 : i]
        methods["seven_day_mean"].append(
            (sum(day["max"] for day in week) / 7, actual)
        )
        methods["lag_ridge"].append((predict(weights, features_for(days, i)), actual))

    result = {"year": year, "days": len(test)}
    for name, pairs in methods.items():
        result[name] = round(mean_absolute_error(pairs), 3)
        hot = [pair for pair in pairs if pair[1] >= 40]
        result[name + "_heatwave"] = (
            round(mean_absolute_error(hot), 3) if hot else None
        )
        result["heatwave_days"] = len(hot)
    return result


def main():
    days = load_days()
    print(f"Lahore daily snapshot: {len(days)} days, {days[0]['date']} to {days[-1]['date']}")
    for year in (2025, 2026):
        result = backtest_year(days, year)
        print(
            f"{year} ({result['days']} days, {result['heatwave_days']} at 40C+): "
            f"persistence MAE {result['persistence']}C, "
            f"7-day mean {result['seven_day_mean']}C, "
            f"lag ridge {result['lag_ridge']}C; "
            f"on heatwave days persistence {result['persistence_heatwave']}C "
            f"vs ridge {result['lag_ridge_heatwave']}C"
        )


if __name__ == "__main__":
    main()
