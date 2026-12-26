"""Checks of the look at why some of the new decks stop early."""

import pytest

from overthink.intervals import Interval
from scripts import bluffs, why_early


def deck(ranks, stop, thinks, kept):
    """A made-up deck. Every interval is 1% wide."""
    numbers = (stop, thinks, kept, 50, 5, 45, 40)
    values = [Interval(one, one * 0.99, one * 1.01) for one in numbers]
    return why_early.Deck(ranks, *values)


def test_an_early_deck_is_as_expected_only_if_the_spot_makes_the_harm():
    assert deck(16, 60, 1.2, 0.9).as_expected
    assert not deck(16, 60, 1.2, 1.1).as_expected  # still harmful without the spot
    assert not deck(16, 60, 0.95, 0.9).as_expected  # not harmful at all


def test_the_verdict_says_yes_only_if_every_early_deck_fits():
    late = deck(13, 145, 0.82, 0.8)
    good, bad = deck(16, 60, 1.2, 0.9), deck(15, 54, 1.4, 1.3)
    assert "in every deck" in why_early.verdict([late, good])
    words = why_early.verdict([late, good, bad])
    assert "only in part" in words and "Of the 2 decks" in words and "1 behave as expected" in words
    assert "none of them" in why_early.verdict([late, bad])


def test_a_late_deck_that_changes_as_much_speaks_against_the_reason():
    assert "only in part" in why_early.verdict([deck(13, 145, 1.4, 0.9), deck(16, 60, 1.2, 0.9)])


def test_only_big_decks_with_new_starts_are_compared():
    numbers = {name: 0.5 for name in bluffs.RATIOS | bluffs.SHARES}
    numbers["folds_thinking"] = 0.7
    decks = [{"ranks": n, "bots": {"same": [numbers, numbers]}} for n in (16, 8, 13, 10)]
    stop = {"new": {"centre": 50.0, "low": 45.0, "high": 55.0}}
    found = why_early.collect(decks, {f"leduc-{n}": stop for n in (8, 10, 16)})
    assert [one.ranks for one in found] == [10, 16]  # 8 is small, 13 has no new starts
    assert found[0].bluffed.centre == pytest.approx(50)  # in percent
    assert found[0].folds.centre == pytest.approx(70)
    assert found[0].folds_itself.centre == pytest.approx(50)


def test_the_report_names_every_early_deck():
    words = "\n\n".join(
        why_early.report([deck(13, 145, 0.8, 0.8), deck(15, 54, 1.4, 0.9), deck(16, 60, 1.2, 0.9)])
    )
    assert "With 15 and 16 ranks, thinking once stops" in words
    assert "| 13 ranks |" in words
