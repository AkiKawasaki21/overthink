"""Checks of the side experiment on why the backfire fades."""

import numpy as np
import pytest

from overthink.leduc import make_leduc
from overthink.mixing import is_mixed
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from scripts import why_fade


def bot(ranks=3, passes=20):
    game = make_leduc(ranks)
    return game, average_strategy(train(game, start_training(game, 1), passes))


def test_old_mixes_are_kept_and_the_rest_is_new():
    game, old = bot()
    new = uniform_strategy(game)
    both = why_fade.keep_mixes(old, new)
    for a, b, made in zip(old.round2, new.round2, both.round2, strict=True):
        mixed = is_mixed(a)
        assert mixed.any() and not mixed.all()
        np.testing.assert_array_equal(made[:, mixed], a[:, mixed])
        np.testing.assert_array_equal(made[:, ~mixed], b[:, ~mixed])
    assert both.round1 is old.round1


def test_a_blurred_belief_rules_nothing_out():
    game, old = bot()
    soft = why_fade.blurred(game, old)
    for a, b in zip(old.round1, soft.round1, strict=True):
        assert b.min() >= why_fade.BLUR / 3
        np.testing.assert_allclose(b.sum(axis=0), 1.0)
        assert np.abs(a - b).max() <= why_fade.BLUR
    assert soft.round2 is old.round2


def test_what_goes_away_when_a_cause_is_switched_off():
    seeds = [{"long": x, "keeps_mixes": 0.25 * x, "blurred": 1.5 * x} for x in (0.01, 0.02, 0.03)]
    deck = {"ranks": 3, "bots": {"most": seeds}}
    assert why_fade.goes_away(deck, "most", "keeps_mixes").centre == pytest.approx(75.0)
    worse = why_fade.goes_away(deck, "most", "blurred")
    assert worse.centre == pytest.approx(-50.0)
    assert worse.low <= worse.centre <= worse.high


def test_a_span_names_the_lowest_and_the_highest():
    assert why_fade.span([3.0, -12.0, 55.5]) == "-12.0% to 55.5%"


def made_up_decks(harm=(2.5, 0.25, 0.2, 0.2), kept=(0.1, 0.2, 0.9, 1.4)):
    """Decks for which every sentence of the report is true, unless changed."""

    def seeds(place):
        return [
            {
                "trained": 0.0005 * wobble,
                "short": 0.01 * harm[place] * wobble,
                "long": 0.01 * harm[place] * wobble,
                "keeps_mixes": 0.01 * harm[place] * kept[place] * wobble,
                "blurred": 0.01 * harm[place] * wobble,
                "mixed": 0.5 - 0.05 * place,
            }
            for wobble in (0.99, 1.0, 1.01)
        ]

    return [
        {"ranks": ranks, "passes": {"strong": 256, "most": 1024}}
        | {"bots": {"strong": seeds(place), "most": seeds(place)}}
        for place, ranks in enumerate((3, 6, 8, 16))
    ]


def test_the_report_is_written_when_its_words_are_true():
    text = "\n".join(why_fade.report(made_up_decks()))
    assert "stays between 0.200% and 0.250%" in text
    assert "50.0% of the strong bot's play with 3 ranks and 35.0% with 16" in text


@pytest.mark.parametrize(
    "change", [{"harm": (0.3, 0.25, 0.2, 0.2)}, {"kept": (0.1, 0.8, 0.9, 1.4)}]
)
def test_the_report_refuses_words_that_are_not_true(change):
    with pytest.raises(ValueError, match="no longer say"):
        why_fade.report(made_up_decks(**change))
