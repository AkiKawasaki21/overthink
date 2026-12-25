"""Checks of the rule that is fitted on small decks."""

import math

import pytest

from overthink.rule import SHAPES, choose, fit, usual_miss

SMALL = (3, 4, 5, 6, 8)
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
