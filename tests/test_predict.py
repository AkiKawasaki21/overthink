"""Checks that PREDICTION.md says what the rule says, in the form the tests read."""

import pytest

from overthink import answers
from overthink.answers import read_prediction, three_numbers
from overthink.locks import UNLOCK_TAG
from overthink.rule import SHAPES, SMALL_DECKS, Fit, guess
from overthink.runs import Run, read_curves
from overthink.tables import UNSURE, WAYS, Group
from scripts import predict
from tests.made_up import PLAN, results
from tests.repos import commit, git

DECKS = {"leduc": {"open": [3, 4, 5, 6, 8, 10, 16], "scored": [4, 16], "locked": [20]}}
MORE = {**PLAN, "games": {**PLAN["games"], **DECKS}}


def world(floor=lambda size: 0.05 / size):
    """Thinking halves the loss and leaves a floor, which is smaller in bigger decks."""

    def load(family, size, kind, timing):
        settings = {"gain": 0.8} if kind == "resolving" else {"gain": 0.5, "floor": floor(size)}
        run = Run(f"{family}-{size}", "full", kind)
        return Group(read_curves(results(run, **settings), timing))

    return load


def test_the_prediction_is_complete_and_follows_the_rule():
    text = predict.make(MORE, world())
    numbers = read_prediction(text)
    assert set(numbers) == {"leduc-20", "liars_dice-6", "goofspiel-5"}
    simple = {n: three_numbers(world()("leduc", n, "simple", "once").seeds) for n in SMALL_DECKS}
    small = guess({n: found["stopping_point"] for n, found in simple.items()})
    told = numbers["leduc-20"]["once"]["small_sizes"]["stopping_point"]
    assert told == pytest.approx(small.at(20)[1], rel=1e-3)


def test_goofspiel_is_copied_from_its_only_open_size():
    numbers = read_prediction(predict.make(MORE, world()))
    four_cards = three_numbers(world()("goofspiel", 4, "simple", "once").seeds)
    assert numbers["goofspiel-5"]["once"]["worth"] == pytest.approx(four_cards["worth"], rel=1e-3)


def test_a_perfect_prediction_passes_the_frozen_tests():
    """In a world where nothing changes with size, the rule must get everything right."""
    same = world(floor=lambda size: 0.01)
    numbers = read_prediction(predict.make(MORE, same))

    def source(family, size, kind, timing):
        return same(family, size, kind, timing).seeds

    right = answers.rule_predicts(source, "once", numbers)
    # break-even hands do change with size in the made-up world, along a power law
    assert right.answer == "yes", right.evidence
    assert answers.safe_rate_holds(source, "once", numbers).answer == "yes"


def test_a_number_that_does_not_exist_is_written_as_null():
    never_stops = world(floor=lambda size: 0.0)
    numbers = read_prediction(predict.make(MORE, never_stops))
    assert numbers["leduc-20"]["once"]["all_sizes"]["stopping_point"] is None
    assert "does not exist" in predict.make(MORE, never_stops)


def test_formulas_have_their_numbers_filled_in():
    assert predict.formula(None) == "does not exist"
    assert predict.formula(Fit(SHAPES[0], (0.0,))) == "1.00"
    assert predict.formula(Fit(SHAPES[1], (0.0, -0.5))) == "1.00 * n^-0.5"
    assert predict.formula(Fit(SHAPES[2], (0.0, 2.0))) == "1.00 * e^(2/n)"


def test_nothing_is_written_once_the_games_are_open(monkeypatch, repo):
    commit(repo, "PREDICTION.md", "20 ranks: 1.5")
    assert not predict.games_were_opened(repo)
    git(repo, "tag", UNLOCK_TAG)
    (repo / "PREDICTION.md").write_text("20 ranks: 1.6")  # tampering does not help
    monkeypatch.setattr(predict, "ROOT", repo)
    assert predict.main() == 1
    assert (repo / "PREDICTION.md").read_text() == "20 ranks: 1.6"


def test_a_number_in_a_single_deck_has_no_usual_miss():
    values = {name: {3: 2.0, 4: None, 5: None, 6: None, 8: None} for name in predict.NAMES}
    guesses = {name: guess(seen) for name, seen in values.items()}
    learned = predict.Learned(dict.fromkeys(WAYS, values), dict.fromkeys(WAYS, guesses))
    assert "does not exist" in predict.prediction_table(learned, 20)
    assert predict.shapes_table(learned)


def test_the_worst_fit_is_named_in_advance():
    flat = {n: 2.0 for n in (3, 4, 5, 6, 8, 10, 13)}
    values = {name: {**flat, 16: 2.0} for name in predict.NAMES}
    values["stopping_point"] = {**flat, 16: 6.0}
    guesses = {name: guess(seen) for name, seen in values.items()}
    learned = predict.Learned(dict.fromkeys(WAYS, values), dict.fromkeys(WAYS, guesses))
    worst = predict.worst_miss(learned, "once")
    assert (worst.name, worst.ranks, worst.truth) == ("stopping_point", 16, 6.0)
    assert worst.factor == pytest.approx(6.0 / worst.curve)
    text = predict.doubt(learned)
    assert text.count("test 6 may well be a no") == len(WAYS)  # it says so for each way
    assert "- Thinking once: passes after which" in text


def test_a_good_fit_raises_no_doubt():
    values = {name: dict.fromkeys((3, 4, 5, 6, 8, 16), 2.0) for name in predict.NAMES}
    guesses = {name: guess(seen) for name, seen in values.items()}
    learned = predict.Learned(dict.fromkeys(WAYS, values), dict.fromkeys(WAYS, guesses))
    assert "may well be a no" not in predict.doubt(learned)


def test_the_table_shows_every_value_that_the_rule_uses():
    """A stopping point without an interval still has a value, and the rule reads it."""
    assert predict.with_the_value_used(UNSURE, 164.2) == "164 (no interval)"
    assert predict.with_the_value_used("8.50 (6.37 to 11.3)", 8.5) == "8.50 (6.37 to 11.3)"
    assert predict.with_the_value_used("never pays", None) == "never pays"
