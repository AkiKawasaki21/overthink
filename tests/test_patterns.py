"""Checks of the two patterns that were noticed after the locked games opened."""

import pytest

from overthink import patterns
from overthink.intervals import Interval
from overthink.locks import ROOT
from overthink.measures import WEAK_SHARE, Curves, average, bot_at
from overthink.runs import RUNS, Run, load_curves

STEPS = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)
LEVELS = tuple(2**k for k in range(11))


def curves(after):
    """Loss 1/passes without thinking. `after(level, steps)` is the loss with it."""
    return Curves(
        levels=LEVELS,
        budgets=STEPS,
        random_play_loss=1.0,
        trained=tuple(1 / level for level in LEVELS),
        thinking=tuple(tuple(after(level, steps) for steps in STEPS) for level in LEVELS),
        positions_per_level=1.0,
        positions_per_hand=tuple(tuple(1.0 for _ in STEPS) for _ in LEVELS),
    )


def test_a_solver_as_good_as_its_steps_gives_a_steady_rate():
    # thinking gives the loss of 0.8 passes per step, whatever the bot was before
    steady = curves(lambda level, steps: 1 / (patterns.RATE * steps))
    for steps in (16, 128, 1024):
        found = patterns.passes_per_step(steps)(steady)
        assert found == pytest.approx(patterns.RATE, rel=0.05)
        assert patterns.near_the_rate(found)


def test_the_rate_allows_a_factor_of_one_and_a_half():
    assert patterns.near_the_rate(1.199) and patterns.near_the_rate(0.534)
    assert not patterns.near_the_rate(1.201) and not patterns.near_the_rate(0.533)
    assert not patterns.near_the_rate(None)


def test_a_bot_that_never_stops_gaining_has_no_rate():
    always_better = curves(lambda level, steps: 0.5 / level)
    assert patterns.passes_per_step(16)(always_better) is None


@pytest.mark.parametrize(
    ("best", "at_the_end", "expected"), [(16, 1.1, True), (16, 0.9, False), (64, 1.1, False)]
)
def test_more_steps_hurt_only_if_few_are_best_and_many_are_worse_than_none(
    best, at_the_end, expected
):
    def after(level, steps):
        share = 0.6 if steps == best else at_the_end if steps == 1024 else 0.95
        return share / level

    made = curves(after)
    assert patterns.best_steps(made) == best
    assert patterns.more_steps_hurt(made) is expected


def test_a_rate_is_judged_by_its_middle_even_without_an_interval():
    rate = patterns.Rate(0.9, None)
    assert rate.near and not rate.wholly_near
    assert patterns.Rate(0.9, Interval(0.9, 0.7, 1.1)).wholly_near
    assert not patterns.Rate(0.9, Interval(0.9, 0.7, 1.3)).wholly_near
    assert not patterns.Rate(None, None).near


def test_worse_than_no_thinking_means_the_same_in_loss_and_in_training():
    seeds = load_curves(ROOT / RUNS, Run("leduc-8", "full", "simple"), "every_move")
    typical = average(seeds)
    bot = bot_at(typical, WEAK_SHARE)
    worths = patterns.worths(typical)
    assert bot is not None and list(worths) == list(STEPS)
    for steps, worth in worths.items():
        hurts = patterns.weak_ratio(steps)(typical) > 1
        assert worth is not None and (worth < 1) == hurts == (bot.thinking[steps] > bot.loss)
