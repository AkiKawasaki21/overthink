"""Checks that the comparison of the prediction with the truth says what the frozen tests say."""

import pytest

from overthink.answers import LOCKED_QUESTIONS, QUESTIONS, YES, read_prediction
from overthink.runs import Run, read_curves
from overthink.tables import WAYS, Group, game_words
from scripts import locked_games, predict
from tests.made_up import PLAN, results

DECKS = {"leduc": {"open": [3, 4, 5, 6, 8, 10, 16], "scored": [4, 8, 16], "locked": [20]}}
MORE = {**PLAN, "games": {**PLAN["games"], **DECKS}}


def world(floor=lambda game: 0.01):
    """Simple thinking halves the loss, but leaves a floor. Safe thinking gains less, without it."""

    def load(family, size, kind, timing):
        simple = {"gain": 0.5, "floor": floor(f"{family}-{size}")}
        run = Run(f"{family}-{size}", "full", kind)
        settings = simple if kind == "simple" else {"gain": 0.8}
        return Group(read_curves(results(run, **settings), timing))

    return load


def only_locked(floor):
    """The same world, but with another floor in the locked games."""
    locked = ("leduc-20", "liars_dice-6", "goofspiel-5")
    return world(lambda game: floor if game in locked else 0.01)


PREDICTION = read_prediction(predict.make(MORE, world()))


def by_name(truth):
    rows = locked_games.main_test(truth, MORE, PREDICTION)
    return {(row.name, row.timing): row for row in rows}


def test_every_predicted_number_is_compared():
    rows = by_name(world())
    assert set(rows) == {(name, timing) for name in predict.NAMES for timing in WAYS}
    assert all(row.right for row in rows.values())
    numbers = [value for row in rows.values() for value in (row.rule, row.small) if value]
    assert len(numbers) == 14  # everything that PREDICTION.md says about 20 ranks


def test_right_does_not_mean_inside_the_interval():
    rows = by_name(world())
    stop = rows["stopping_point", "once"]
    assert stop.right and stop.low < stop.real < stop.high
    close = stop._replace(rule=stop.high * 1.01)  # a little off, but well within the factor
    assert locked_games.inside([stop, close, stop._replace(low=None, high=None)]) == (1, 2)
    text = locked_games.inside_words([stop, close])
    assert text.startswith("Right does not mean exact: 1 of 2 predictions lie outside")


def test_the_stricter_reading_wants_the_whole_interval_within_the_factor():
    rows = by_name(world())
    stop = rows["stopping_point", "once"]
    sure = stop._replace(rule=1.0, low=0.9, high=1.2)
    shaky = stop._replace(rule=1.0, low=0.75, high=1.2)  # 1 / 0.75 is more than 1.25
    assert locked_games.surely_right([sure, shaky]) == [True, False]
    safe = sure._replace(name="safe_worth")  # test 9 allows less: a factor of 1.10
    assert locked_games.surely_right([safe]) == [False]
    text = locked_games.stricter_words([sure, shaky, sure._replace(timing="every_move")])
    assert "2 of 3" in text and "test 6 would be a no for thinking once" in text
    assert "every move" not in text


def test_a_surprise_in_the_locked_game_makes_a_number_wrong():
    rows = by_name(only_locked(0.1))
    stop = rows["stopping_point", "once"]
    assert not stop.right and stop.rule > stop.real
    assert locked_games.off(stop.rule, stop.real).endswith("(too high)")
    assert rows["safe_worth", "once"].right  # safe thinking did not change


def test_the_frozen_tests_have_the_last_word(monkeypatch):
    surprise = only_locked(0.1)
    verdicts = locked_games.frozen_verdicts(surprise, PREDICTION)
    rows = locked_games.main_test(surprise, MORE, PREDICTION)
    locked_games.check_agreement(rows, verdicts)
    assert verdicts["6"]["once"].answer != YES and verdicts["9"]["once"].answer == YES
    monkeypatch.setattr(locked_games, "_is_right", lambda *_: True)
    with pytest.raises(ValueError, match="test 6"):
        locked_games.check_agreement(locked_games.main_test(surprise, MORE, PREDICTION), verdicts)


def test_a_number_that_does_not_exist_is_right_only_if_that_was_predicted():
    assert locked_games.off(None, None) == "right, it does not exist"
    assert locked_games.off(3.0, None) == "wrong, it does not exist"
    assert locked_games.off(None, 3.0) == "wrong, it exists"
    always_helps = by_name(only_locked(0.0))["stopping_point", "once"]
    assert always_helps.real is None and not always_helps.right
    assert always_helps.shown == "always helped"


def test_misses_are_factors_with_a_direction():
    assert locked_games.off(3.0, 2.0) == "1.50 (too high)"
    assert locked_games.off(2.0, 3.0) == "1.50 (too low)"
    assert locked_games.off(2.0, 2.001) == "1.00"


def test_other_random_starts_show_how_much_was_luck():
    sure = locked_games.redrawn(world(), PREDICTION, draws=20)
    assert {(luck.test, luck.timing) for luck in sure} == {(t, w) for t in "69" for w in WAYS}
    assert all(luck.yes == 1.0 and luck.weakest is None for luck in sure)
    surprised = locked_games.redrawn(only_locked(0.1), PREDICTION, draws=20)
    six = next(luck for luck in surprised if (luck.test, luck.timing) == ("6", "once"))
    assert six.yes == 0.0 and six.weakest in predict.NAMES
    text = locked_games.luck_words(surprised)
    assert "Thinking once, test 6 then says yes in 0.0% of the draws" in text
    assert "test 9 in 100.0%" in text


def source(load):
    return lambda family, size, kind, timing: load(family, size, kind, timing).seeds


def test_the_other_tests_are_repeated_on_each_locked_game():
    found = locked_games.repeated(MORE, source(world()))
    assert set(found) == set(QUESTIONS)
    assert set(found["1"]["once"]) == {"leduc", "liars_dice", "goofspiel"}
    assert set(found["2"]["once"]) == {"leduc", "liars_dice"}  # two sizes are too few for a trend
    text = locked_games.repeated_table(MORE, found)
    assert "| Leduc, 20 ranks | Liar's Dice, 6 sides | Goofspiel, 5 cards |" in text
    trend = next(line for line in text.splitlines() if line.startswith("| 2 "))
    assert trend.endswith("| too few sizes |")


def test_trends_get_the_locked_size_on_top_of_the_scored_ones():
    steady, turn = (
        locked_games.with_locked(MORE, key)["games"]["leduc"]["scored"] for key in ("1", "4")
    )
    assert steady == [20] and turn == [4, 8, 16, 20]


def test_the_report_covers_all_locked_games_and_counts_what_was_right():
    load = only_locked(0.1)
    verdicts = locked_games.frozen_verdicts(load, PREDICTION)
    main = locked_games.main_test(load, MORE, PREDICTION)
    others = locked_games.other_games(load, MORE, PREDICTION)
    assert {row.game for row in others} == {"liars_dice-6", "goofspiel-5"}
    again = locked_games.repeated(MORE, source(load))
    behind = locked_games.behind(MORE, source(load))
    luck = locked_games.redrawn(load, PREDICTION, draws=3)
    text = "\n".join(locked_games.report(verdicts, main, luck, others, again, behind, MORE))
    for words in LOCKED_QUESTIONS.values():
        assert words in text
    assert "Copying 16 ranks is closer than the rule for" in text
    right = sum(row.right for row in main if row.timing == "once" and row.name != predict.SAFE)
    assert f"({right} of 3)" in text and "(1 of 1)" in text
    for game in ("liars_dice-6", "goofspiel-5"):
        close = sum(locked_games.is_close(x.guess, x.real, 1.25) for x in others if x.game == game)
        assert f"**{game_words(game)}.** {close} of 8 guesses are within a factor of 1.25" in text
