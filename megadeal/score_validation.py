"""Descriptive score validation, not investment advice or a strategy optimizer.

Point-in-time data, ordered holdout, cost sensitivity, factor lifecycle and
multiple-testing control matter. Results do not forecast future returns.
"""

import math
import statistics


def holdout_split(deals, fraction=.25):
    if not 0 < fraction < 1:
        raise ValueError("fraction must be 0–1")
    rows = sorted(deals, key=lambda row: (row.get("fetched_at", ""), row.get("id", 0)))
    cut = max(1, min(len(rows), int(len(rows) * (1 - fraction))))
    return rows[:cut], rows[cut:]


def retention(in_sample, out_of_sample):
    inside = statistics.mean(in_sample) if in_sample else None
    outside = statistics.mean(out_of_sample) if out_of_sample else None
    return outside / inside if inside and outside is not None else None


def benjamini_hochberg(p_values):
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in p_values):
        raise ValueError("Invalid p values")
    ordered = sorted(enumerate(p_values), key=lambda row: row[1])
    results = [0.0] * len(ordered)
    minimum = 1.0
    for index in range(len(ordered) - 1, -1, -1):
        original, value = ordered[index]
        minimum = min(minimum, value * len(ordered) / (index + 1))
        results[original] = minimum
    return results


def validate_scores(store, fraction=.25):
    train, holdout = holdout_split(store.query("SELECT * FROM deals"), fraction)
    return {"training_count": len(train), "holdout_count": len(holdout),
            "mean_score_retention": retention([row["score"] for row in train], [row["score"] for row in holdout]),
            "warning": "Descriptive score retention, not out-of-sample predictive IC; outcome labels are required for that. Results do not forecast future returns.",
            "cost_aware": "Subtract claim time, fees and risk penalties before evaluating value"}
