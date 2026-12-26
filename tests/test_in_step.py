"""Checks of the script that asks why the usual start trains worse poker bots."""

import math

import numpy as np
import pytest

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


def runs(**changes):
    """Two random starts of a deck where the idea holds. Typical losses, the usual start's is 1."""
    fine = {
        look.USUAL: [1.0],
        look.UNTOUCHED: [1.0],
        look.OWN_MIX: [0.50, 0.51],
        look.SHARED_MIX: [0.80, 0.81],
        look.OWN_AMOUNT: [0.60, 0.61],
        look.SPOT_AMOUNT: [0.90, 0.91],
        look.ONE_AMOUNT: [1.00, 1.01],
    }
    return {**fine, **changes}


def test_what_a_deck_says():
    deck = look.deck_of(runs())
    assert deck.gain[look.OWN_MIX].centre == pytest.approx((0.50 * 0.51) ** -0.5)
    assert deck.gone.centre == pytest.approx(1 - math.log(0.80 * 0.81) / math.log(0.50 * 0.51))
    assert deck.own_over_spot.centre == pytest.approx((0.90 * 0.91 / 0.60 / 0.61) ** 0.5)
    again = look.deck_of(runs(**{look.UNTOUCHED: [0.9]}))
    assert again.gain[look.OWN_AMOUNT].centre == pytest.approx(
        0.9 * deck.gain[look.OWN_AMOUNT].centre
    )
    assert again.gain[look.OWN_MIX] == deck.gain[look.OWN_MIX]


def test_when_the_idea_holds_in_a_deck():
    assert look.first_test(look.deck_of(runs())) and look.second_test(look.deck_of(runs()))
    nothing_gone = look.deck_of(runs(**{look.SHARED_MIX: [0.50, 0.51]}))
    assert not look.first_test(nothing_gone) and look.second_test(nothing_gone)
    no_gain = look.deck_of(runs(**{look.OWN_AMOUNT: [1.0, 1.01], look.SPOT_AMOUNT: [1.2, 1.21]}))
    assert not look.second_test(no_gain)
    no_better_than_a_spot = look.deck_of(runs(**{look.SPOT_AMOUNT: [0.60, 0.61]}))
    assert not look.second_test(no_better_than_a_spot)


@pytest.mark.parametrize(("right", "asked", "holds"), [(12, 13, True), (11, 13, False)])
def test_the_idea_needs_nine_decks_in_ten(right, asked, holds):
    assert look.holds(right, asked) is holds


def test_one_start_run_again_gives_the_saved_numbers():
    saved = look.read_saved()
    assert sorted(saved) == look.sizes()
    again = look.run_start(4, 7)
    for kind, loss in again.items():
        assert loss == pytest.approx(saved[4][kind][6], rel=1e-8), kind


@pytest.mark.parametrize(
    ("kind", "losses", "words"),
    [
        (look.SHARED_MIX, [0.50, 0.51], "sharing a mix costs part of the gain in every deck"),
        (look.SHARED_MIX, [1.00, 1.01], "but never all of it"),
        (look.OWN_AMOUNT, [0.60, 0.61], "random amounts bring nothing in any deck"),
    ],
)
def test_a_sentence_that_is_no_longer_true_stops_the_report(kind, losses, words):
    saved = look.read_saved()
    changed = {
        **saved,
        6: {**saved[6], look.USUAL: [1.0], look.UNTOUCHED: [1.0], kind: losses * 10},
    }
    changed[6][look.OWN_MIX] = [0.50, 0.51] * 10
    with pytest.raises(ValueError, match=words):
        look.report(changed)
