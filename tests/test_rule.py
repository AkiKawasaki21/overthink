"""Checks of the rule that is fitted on small decks."""

import math

import pytest

from overthink.rule import MOST_WEIGHTS, SHAPES, SMALL_DECKS, choose, fit, guess, usual_miss

SMALL = SMALL_DECKS
NO_CHANGE, POWER, LEVELS_OFF = SHAPES


def points(function, wobble=0.0):
    """Made-up decks. The wobble goes up and down from deck to deck."""
    return {n: function(n) * (1 + wobble * (-1) ** i) for i, n in enumerate(SMALL)}


@pytest.mark.parametrize(
    ("shape", "truth"),
    [
        (NO_CHANGE, lambda n: 7.0),
        (POWER, lambda n: 2.0 * n**1.3),
        (LEVELS_OFF, lambda n: 1.4 * math.exp(1.5 / n)),
    ],
)
def test_the_true_shape_is_found_and_predicts_a_big_deck(shape, truth):
    decks = points(truth, wobble=0.001)
    assert choose(decks) is shape
    assert fit(shape, decks).at(20) == pytest.approx(truth(20), rel=0.01)


def test_ties_go_to_the_simpler_shape():
    assert choose(points(lambda n: 3.0)) is NO_CHANGE


def test_noise_alone_does_not_buy_a_harder_shape():
    assert choose(points(lambda n: 3.0, wobble=0.05)) is NO_CHANGE


def test_the_usual_miss_is_a_factor():
    decks = points(lambda n: 2.0 * n)
    assert usual_miss(POWER, decks) == pytest.approx(1.0)
    assert usual_miss(NO_CHANGE, decks) > 1.3


def test_a_shape_needs_enough_decks():
    with pytest.raises(ValueError):
        fit(POWER, {3: 1.0})


def test_no_shape_has_more_weights_than_we_say():
    assert max(len(shape.terms(3.0)) for shape in SHAPES) == MOST_WEIGHTS


def test_big_decks_move_the_fit_but_never_the_shape():
    decks = {**points(lambda n: 2.0 * n), 10: 5.0, 13: 5.0, 16: 5.0}
    found = guess(decks)
    assert found.shape is POWER
    all_decks, small_decks = found.at(20)
    assert small_decks == pytest.approx(40.0)
    assert all_decks < 20


def test_a_number_exists_if_the_biggest_deck_has_it():
    decks = {**points(lambda n: 2.0 * n), 10: 20.0, 13: 26.0, 16: 32.0}
    gone_when_big = {**decks, 16: None}
    assert guess(gone_when_big).at(20) == (None, pytest.approx(40.0))
    gone_at_8 = {**decks, 8: None}
    assert guess(gone_at_8).at(20) == (pytest.approx(40.0), None)
    missing_in_between = {**decks, 4: None, 13: None}
    assert guess(missing_in_between).at(20) == (pytest.approx(40.0), pytest.approx(40.0))


def test_a_number_that_never_exists_is_predicted_not_to():
    found = guess(dict.fromkeys((*SMALL, 10, 13, 16)))
    assert found.at(20) == (None, None)
    assert found.shape is None


def test_too_few_small_decks_leave_only_no_change():
    few = {3: None, 4: None, 5: None, 6: 2.0, 8: 8.0, 10: 9.0, 13: 9.0, 16: 9.0}
    found = guess(few)
    assert found.shape is NO_CHANGE
    assert found.at(20)[1] == pytest.approx(4.0)
