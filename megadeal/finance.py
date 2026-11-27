"""Standalone Batch C finance functions; Batch B vertical registry is read-only.

Documented possible no-key inputs: CoinGecko, DeFiLlama, Alternative.me.
Whales/gas/liquidations are supplied imports, never guaranteed live feeds.
"""

import math
import statistics


REGISTRY_ENTRY = {"slug": "finance", "name": "Finance", "mode": "user-supplied data only"}


def screen_assets(assets, filters):
    return [row for row in assets if all(row.get(key) is not None and (bounds.get("min") is None or row[key] >= bounds["min"])
            and (bounds.get("max") is None or row[key] <= bounds["max"]) for key, bounds in filters.items())]


def correlation_matrix(series):
    result = {}
    for name, left in series.items():
        result[name] = {}
        for other, right in series.items():
            if len(left) != len(right) or len(left) < 2:
                result[name][other] = None
                continue
            average_left, average_right = statistics.mean(left), statistics.mean(right)
            numerator = sum((first - average_left) * (second - average_right) for first, second in zip(left, right))
            denominator = math.sqrt(sum((value - average_left) ** 2 for value in left) * sum((value - average_right) ** 2 for value in right))
            result[name][other] = numerator / denominator if denominator else None
    return result
