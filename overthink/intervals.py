"""95% intervals over random seeds.

One method serves every measure: leave out one seed at a time and see how much the measure
moves (the jackknife). For a plain average this is exactly the usual t-interval.
"""

import math
from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np
from scipy import stats

CONFIDENCE = 0.95


class Interval(NamedTuple):
    """A measure and the range that should hold its true value 95% of the time."""

    centre: float
    low: float
    high: float


def interval[Seed](seeds: Sequence[Seed], measure: Callable[[Sequence[Seed]], float]) -> Interval:
    """A 95% interval for `measure`, where each item of `seeds` is one seed's results."""
    count = len(seeds)
    if count < 2:
        raise ValueError("an interval needs at least two seeds")
    centre = measure(seeds)
    without = np.array([measure([*seeds[:i], *seeds[i + 1 :]]) for i in range(count)])
    each = count * centre - (count - 1) * without
    error = each.std(ddof=1) / math.sqrt(count)
    reach = float(stats.t.ppf((1 + CONFIDENCE) / 2, count - 1) * error)
    return Interval(centre, centre - reach, centre + reach)


def on_log_scale(result: Interval) -> Interval:
    """Turn an interval for a logarithm into one for the number itself."""
    return Interval(*(math.exp(value) for value in result))


def typical(values: Sequence[float]) -> Interval:
    """The geometric average of positive numbers, one per seed, with its interval."""
    logs = [math.log(value) for value in values]
    return on_log_scale(interval(logs, lambda chosen: sum(chosen) / len(chosen)))
