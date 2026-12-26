"""Checks of the script that asks why the usual start trains worse poker bots."""

import numpy as np
import pytest

from overthink.intervals import Interval
from overthink.leduc import make_leduc
from overthink.leduc_layout import from_fast
from overthink.solver import normalise
from overthink.sweep import first_regrets, open_game
from scripts import in_step as look
from scripts.figures import load

RANKS = 5


def blocks(kind, seed=3):
    """The first regrets of every decision, with the hands in the last place."""
    leduc = make_leduc(RANKS)
    found = from_fast(leduc, look.begin(RANKS, kind, seed))
    return [*found.round1, *found.round2]


def test_own_mixes_are_the_random_starts_of_the_plan():
    game = open_game("leduc", RANKS)
    assert np.array_equal(look.begin(RANKS, look.OWN_MIX, 3), first_regrets(game, 3))
    saved = load(f"leduc-{RANKS}", "simple", "once").seeds[2]
    assert look.losses(RANKS, look.begin(RANKS, look.OWN_MIX, 3)) == pytest.approx(
        [loss for level, loss in zip(saved.levels, saved.trained, strict=True) if level >= 8],
        rel=1e-8,
    )


def test_a_shared_mix_is_the_same_for_every_hand_of_a_spot_only():
    for block in blocks(look.SHARED_MIX):
        assert np.all(block == block[..., :1])
        assert np.all(np.ptp(block, axis=0) > 0)  # but not the same for every move
    first, *_, last = blocks(look.SHARED_MIX)
    assert np.ptp(last[0, :, :, 0]) > 0  # and not the same for every spot
    assert first.max() < 1e-7  # tiny, so it decides the first pass only


AMOUNTS = (look.OWN_AMOUNT, look.SPOT_AMOUNT, look.ONE_AMOUNT)


def factors(kind):
    """What each regret was multiplied by, [spot, hand] for every block and move. Regrets that are
    zero after the first pass have none."""
    found = []
    for before, after in zip(blocks(look.UNTOUCHED), blocks(kind), strict=True):
        with np.errstate(invalid="ignore"):
            found.append((after / before).reshape(-1, RANKS))
    return np.concatenate(found)


@pytest.mark.parametrize("kind", AMOUNTS)
def test_an_amount_changes_no_hands_next_move(kind):
    for before, after in zip(blocks(look.UNTOUCHED), blocks(kind), strict=True):
        assert np.allclose(normalise(before), normalise(after))
    assert not np.allclose(np.nan_to_num(factors(kind), nan=1.0), 1.0)


def test_amounts_belong_to_a_hand_a_spot_or_the_whole_game():
    several = [row[~np.isnan(row)] for row in factors(look.OWN_AMOUNT)]
    assert all(len(set(np.round(row, 9))) == len(row) for row in several)
    spots = [set(np.round(row[~np.isnan(row)], 9)) for row in factors(look.SPOT_AMOUNT)]
    assert max(map(len, spots)) == 1 < len(set().union(*spots))
    whole = factors(look.ONE_AMOUNT)
    assert np.nanmax(whole) == pytest.approx(np.nanmin(whole))


def test_after_the_usual_first_pass_every_hand_opens_the_same_way():
    """Why some branches learn nothing at first: nobody goes there."""
    opening = normalise(blocks(look.UNTOUCHED)[0])
    assert np.all(opening == opening[:, :1])


def test_going_on_after_the_usual_first_pass_is_the_usual_start():
    usual = np.array(look.losses(RANKS, None))
    again = np.array(look.losses(RANKS, look.begin(RANKS, look.UNTOUCHED, 0)))
    assert np.abs(np.log(again / usual)).max() < 0.35  # one more pass, and nothing else
    assert abs(np.log(again / usual).mean()) < 0.1


def test_the_share_that_is_gone():
    own, shared = [0.4, 0.6], [0.1, 0.3]
    assert look.gone(own, shared).centre == pytest.approx(1 - 0.2 / 0.5)
    assert look.gone(own, own).centre == pytest.approx(0)


def deck(**changes):
    """A deck where the idea holds."""
    fine = look.Deck(
        advantage={
            look.OWN_MIX: Interval(1.6, 1.5, 1.7),
            look.SHARED_MIX: Interval(1.2, 1.1, 1.3),
            look.OWN_AMOUNT: Interval(1.4, 1.3, 1.5),
            look.SPOT_AMOUNT: Interval(1.1, 1.0, 1.2),
            look.ONE_AMOUNT: Interval(1.0, 0.9, 1.1),
        },
        gone=Interval(0.6, 0.4, 0.8),
        own_over_spot=Interval(1.3, 1.1, 1.4),
        restart=1.01,
    )
    return fine._replace(**changes)


def test_when_the_idea_holds_in_a_deck():
    assert look.first_test(deck()) and look.second_test(deck())
    assert not look.first_test(deck(gone=Interval(0.2, -0.1, 0.5)))
    assert not look.second_test(deck(own_over_spot=Interval(1.1, 0.9, 1.3)))
    weak = {**deck().advantage, look.OWN_AMOUNT: Interval(1.1, 0.98, 1.3)}
    assert not look.second_test(deck(advantage=weak))


@pytest.mark.parametrize(("right", "asked", "holds"), [(12, 13, True), (11, 13, False)])
def test_the_idea_needs_nine_decks_in_ten(right, asked, holds):
    assert look.holds(right, asked) is holds
