"""Checks of the side experiment on bluffs and traps."""

import numpy as np
import pytest

from overthink.leduc import OUTCOMES, make_leduc
from overthink.leduc_layout import to_fast
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from scripts import bluffs


def test_the_old_plan_stays_after_one_way_to_end_round_one():
    game = make_leduc(3)
    old = average_strategy(train(game, start_training(game, 1), 20))
    new = uniform_strategy(game)
    both = bluffs.keep_old(old, new, bluffs.RERAISED)
    for a, b, made in zip(old.round2, new.round2, both.round2, strict=True):
        for ending in range(OUTCOMES):
            right = a if ending == bluffs.RERAISED else b
            np.testing.assert_array_equal(made[:, ending], right[:, ending])
    assert both.round1 is old.round1


def test_even_play_folds_one_time_in_three():
    game = make_leduc(5)
    even = uniform_strategy(game)
    assert bluffs.folds_to_a_bluff(game, even, even) == pytest.approx(1 / 3)
    folds = tuple(np.zeros_like(block) for block in even.round2)
    folds[bluffs.AFTER_RAISE][bluffs.FOLD] = 1.0
    always = even._replace(round2=folds)
    assert bluffs.folds_to_a_bluff(game, even, always) == pytest.approx(1.0)


def test_one_bot_gives_every_number():
    game = make_leduc(3)
    bot = average_strategy(train(game, start_training(game, 1), 20))
    found = bluffs.look_at(game, to_fast(game, bot))
    assert set(found) == set(bluffs.RATIOS | bluffs.SHARES)
    assert all(found[name] > 0 for name in bluffs.RATIOS)
    assert all(0 <= found[name] <= 1 for name in bluffs.SHARES)


def made_up_decks(**changes):
    """Decks for which every sentence of the report is true, unless changed."""
    calm = {"thinks": 0.8, "old_after_reraise": 0.8, "old_after_checks": 0.8}
    calm |= {"bluffs_itself": 0.04, "bluffed": 0.0, "traps_itself": 0.3, "trapped": 0.3}
    calm |= {"folds_without": 0.4, "folds_thinking": 0.4}
    near = {**calm, "bluffed": 0.4}
    later = {**near, "bluffed": 0.6}
    storm = {**calm, "thinks": 1.2, "old_after_reraise": 0.9, "bluffed": 0.9}
    storm |= {"folds_thinking": 0.5}
    hurt = {**storm, "thinks": 2.0, "old_after_checks": 1.0, "trapped": 0.9} | changes

    def seeds(values):
        wobbles = (0.99, 1.0, 1.01)
        return [{name: value * wobble for name, value in values.items()} for wobble in wobbles]

    def deck(ranks, same, strong):
        bots = {"same": seeds(same), "strong": seeds(strong)}
        return {"ranks": ranks, "passes": {"same": 96, "strong": 256}, "bots": bots}

    return [
        deck(8, calm, calm),
        deck(13, near, near),
        deck(16, storm, hurt),
        deck(20, later, {**later, "trapped": 0.7}),
    ]


def test_a_share_stays_between_nothing_and_everything():
    seeds = [{"bluffed": share} for share in (1.0, 1.0, 0.9)]
    found = bluffs.read({"bots": {"same": seeds}}, "same", "bluffed")
    assert found.low < found.centre < found.high == 100


def test_the_report_has_a_row_for_every_number():
    text = "\n".join(bluffs.report(made_up_decks()))
    assert "Why does 16 ranks break the pattern?" in text
    assert "much earlier than with 13 and 20" in text
    assert "with 20 ranks 70.0%" in text  # the trap in the deck that was run later
    for words in (bluffs.RATIOS | bluffs.SHARES).values():
        assert text.count(f"| {words} |") == len(bluffs.BOTS)


def test_the_odd_deck_is_compared_with_smaller_and_bigger_ones():
    small, near, odd = bluffs.split(made_up_decks())
    assert [deck["ranks"] for deck in small] == [8]
    assert [deck["ranks"] for deck in near] == [13, 20]
    assert odd["ranks"] == bluffs.ODD == 16


def test_the_report_needs_a_deck_above_the_odd_one():
    with pytest.raises(ValueError, match="a bigger deck was run too"):
        bluffs.report([deck for deck in made_up_decks() if deck["ranks"] <= bluffs.ODD])


def test_the_report_refuses_a_sentence_that_is_no_longer_true():
    with pytest.raises(ValueError, match="strong bots are hurt after two checks"):
        bluffs.report(made_up_decks(old_after_checks=1.9))
