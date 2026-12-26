"""Checks of the measures and tables behind the reports that are not scored."""

import json

import pytest

from overthink.intervals import Interval
from overthink.measures import (
    STRONG_SHARE,
    WEAK_SHARE,
    average,
    crossings_of,
    measured,
    planning_again,
    stop,
    stopping_level,
    strong_ratio,
    weak_hands,
    weak_worth,
    worth_or_limit_at,
)
from overthink.runs import Run, read_curves
from overthink.tables import (
    ALWAYS_HELPED,
    HURT_FROM_THE_START,
    NEVER_PAYS,
    NEVER_THIS_STRONG,
    NOT_REACHED,
    SHAKY,
    STRONGER_FROM_THE_START,
    UNSURE,
    Group,
    best_stored_value,
    compared,
    every_game,
    game_words,
    load_group,
    loss_with_thinking,
    measure,
    number,
    open_games,
    share_kept,
    show,
    show_hands,
    show_ratio,
    show_stop,
    show_worth,
    table,
)
from tests.made_up import PLAN, results

RUN = Run("leduc-8", "full", "simple")


def group(**changes) -> Group:
    settings = {"gain": 0.5, "floor": 0.01, "seeds": [0, 1, 2, 3, 4, 5], **changes}
    return Group(read_curves(results(RUN, **settings), "once"))


@pytest.mark.parametrize("read", [weak_worth(1024), stopping_level(1024), weak_hands])
def test_measures_are_the_frozen_ones(read):
    ours = group()
    assert measure(ours, read) == measured(ours.seeds, read)
    assert ours.typical == average(ours.seeds)


def test_comparing_losses_is_the_frozen_way_to_compare_timings():
    once, every = group(floor=0.0), group(gain=0.6, floor=0.0)
    read = loss_with_thinking(WEAK_SHARE, 1024)

    def ratio(curves):
        first, second = (read(one) for one in curves)
        return second / first

    found = compared([once, every], ratio)
    assert found == pytest.approx(planning_again(once.seeds, every.seeds, WEAK_SHARE, 1024))
    assert found.centre == pytest.approx(1.2)


def test_only_the_same_bots_can_be_compared():
    with pytest.raises(ValueError):
        compared([group(), group(speed=2.0)], lambda curves: 1.0)


def test_a_number_that_does_not_exist_is_none():
    never_strong = group(speed=1000.0)
    assert measure(never_strong, loss_with_thinking(STRONG_SHARE, 1024)) is None
    assert measure(group(), lambda curves: 0.0) is None


def test_the_share_of_worth_that_safety_keeps():
    simple, safe = group(gain=0.5, floor=0.0), group(gain=0.8, floor=0.0)
    found = share_kept(simple, safe)
    whole, part = (measured(one.seeds, weak_worth(1024)).centre for one in (simple, safe))
    assert found.centre == pytest.approx((part - 1) / (whole - 1))
    assert found.low <= found.centre <= found.high
    assert share_kept(simple, simple).centre == pytest.approx(1.0)
    assert share_kept(group(gain=1.5), safe) is None
    worse = share_kept(simple, group(gain=1.1, floor=0.0))  # a safe kind that is worth nothing
    assert worse.low <= worse.centre <= worse.high < 0


def test_a_bot_that_remembers_everything_pays_once():
    ours = group(floor=0.0)
    cheap, dear = (measure(ours, best_stored_value(lambda steps, c=c: c * steps)) for c in (1, 2))
    assert cheap.centre == pytest.approx(2 * dear.centre)
    never = group(gain=1.5)
    assert best_stored_value(lambda steps: steps)(never.typical) == 0.0


def test_worth_off_the_training_curve_shows_the_limit():
    assert show_worth(group()) == show(measure(group(), weak_worth(1024)))
    beats_all = group(gain=1e-7, floor=0.0)  # better than the most training we ran
    most = worth_or_limit_at(WEAK_SHARE, 1024)(beats_all.typical)
    assert show_worth(beats_all) == f"over {number(most)}"
    ruins = group(gain=50.0)  # worse than our least training
    least = worth_or_limit_at(WEAK_SHARE, 1024)(ruins.typical)
    assert show_worth(ruins) == f"under {number(least)}"


def test_a_missing_bot_says_whether_it_came_too_late_or_too_early():
    assert show_worth(group(speed=1e6)) == NEVER_THIS_STRONG
    assert show_ratio(group(speed=1000.0)) == NEVER_THIS_STRONG
    assert show_worth(group(speed=0.1)) == STRONGER_FROM_THE_START
    assert show_ratio(group()) == show(measure(group(), strong_ratio(1024)))


def test_missing_numbers_say_why():
    helps, hurts = group(floor=0.0), group(gain=1.5)
    assert show_stop(helps) == ALWAYS_HELPED
    assert show_stop(hurts) == HURT_FROM_THE_START
    assert show_stop(group()) == show(measure(group(), stopping_level(1024)))
    assert show_hands(hurts) == NEVER_PAYS
    assert show_hands(group(speed=1e6)) == NOT_REACHED  # training never makes a weak bot
    assert show_hands(helps) == show(measure(helps, weak_hands))


def with_ratios(curves, ratios):
    """The same bot, but thinking multiplies its loss by these numbers, level by level."""
    rows = zip(curves.trained, ratios, strict=True)
    return curves._replace(thinking=tuple((x * r,) * len(curves.budgets) for x, r in rows))


def test_a_stop_that_needs_one_special_seed_is_marked():
    seeds = group().seeds
    helps = [0.9] * len(seeds[0].levels)
    stops = [*helps[:-1], 30.0]  # only this seed is ever hurt, and only at the end
    mixed = Group([with_ratios(c, stops if i == 0 else helps) for i, c in enumerate(seeds)])
    assert stop(mixed.typical, 1024) is not None
    assert measure(mixed, stopping_level(1024)) is None
    assert show_stop(mixed) == UNSURE


def test_a_shaky_stopping_point_is_marked():
    seeds = group().seeds
    ups_and_downs = [0.5, 0.6, 1.3, 0.9, 1.4, 1.5, 1.6, 1.7]
    shaky = Group([with_ratios(curves, ups_and_downs) for curves in seeds])
    assert crossings_of(shaky.typical, 1024) == 3
    assert show_stop(shaky).endswith(SHAKY)
    assert SHAKY not in show_stop(group())


def test_files_are_read_once(tmp_path):
    path = tmp_path / RUN.path
    path.parent.mkdir()
    path.write_text(json.dumps(results(RUN)))
    assert load_group(tmp_path, RUN, "once") is load_group(tmp_path, RUN, "once")


@pytest.mark.parametrize(
    ("value", "words"),
    [
        (0, "0"),
        (0.000012345, "0.000012"),
        (0.01234, "0.0123"),
        (1.0, "1.00"),
        (9.876, "9.88"),
        (12.345, "12.3"),
        (186.4, "186"),
        (12345.6, "12,346"),
    ],
)
def test_numbers_show_three_digits_that_matter(value, words):
    assert number(value) == words


def test_words():
    assert show(Interval(1.234, 1.1, 1.4)) == "1.23 (1.10 to 1.40)"
    assert show(None) == NOT_REACHED
    assert game_words("liars_dice-5") == "Liar's Dice, 5 sides"
    assert game_words("leduc-8", PLAN) == "Leduc, 8 ranks"
    assert game_words("leduc-16", PLAN) == "Leduc, 16 ranks *"
    assert game_words("leduc-20", PLAN) == "Leduc, 20 ranks (locked)"
    assert open_games(PLAN, scored=True)[:3] == ["leduc-3", "leduc-4", "leduc-16"]
    assert table(["a", "b"], [["1", "2"]]) == "| a | b |\n|---|---|\n| 1 | 2 |"


def test_locked_games_come_after_the_open_ones_of_their_family():
    games = every_game(PLAN)
    assert games[:5] == ["leduc-3", "leduc-4", "leduc-8", "leduc-16", "leduc-20"]
    assert games[-2:] == ["goofspiel-4", "goofspiel-5"]
    assert set(open_games(PLAN)) < set(games) and len(games) == len(set(games))
