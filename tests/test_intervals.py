"""Checks of the 95% intervals."""

import math

import numpy as np
import pytest
from scipy import stats

from overthink.intervals import interval, typical


def average(values):
    return sum(values) / len(values)


def test_for_an_average_it_is_the_usual_t_interval():
    values = [1.0, 2.0, 4.0, 3.5, 2.2]
    expected = stats.t.interval(0.95, 4, loc=np.mean(values), scale=stats.sem(values))
    result = interval(values, average)
    assert result.centre == pytest.approx(np.mean(values))
    assert (result.low, result.high) == pytest.approx(expected)


def test_typical_works_on_a_log_scale():
    result = typical([1.0, 4.0])
    assert result.centre == pytest.approx(2.0)
    assert result.low * result.high == pytest.approx(4.0)


def test_identical_seeds_give_no_spread():
    assert typical([3.0, 3.0, 3.0]) == pytest.approx((3.0, 3.0, 3.0))


def test_it_covers_the_truth_about_95_percent_of_the_time():
    rng = np.random.default_rng(0)
    hits = 0
    for _ in range(2000):
        result = interval(list(rng.normal(size=10)), lambda v: math.exp(average(v)))
        hits += result.low <= 1.0 <= result.high
    assert 0.92 < hits / 2000 < 0.97


def test_one_seed_has_no_interval():
    with pytest.raises(ValueError):
        interval([1.0], average)
