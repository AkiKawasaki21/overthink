"""Checks the fast solver's thinking against two slower solvers written separately."""

import numpy as np
import pytest

from overthink.cost import thinking_positions_every_move, thinking_positions_per_hand
from overthink.fast import KINDS, TIMINGS, FastGame, OneStepSettings
from overthink.leduc import make_leduc
from overthink.leduc_layout import to_fast
from overthink.plain_games import opening_is_over, openspiel_loss
from overthink.plain_thinking import Thinking, one_step
from overthink.resolving import think_resolving, think_resolving_every_move
from overthink.solver import average_strategy, start_training, train
from overthink.thinking import think_every_move, think_simple
from tests.fast_games import (
    LARGEST_PAYOFF,
    SMALL_GAMES,
    both_ways,
    is_strategy,
    largest_gap,
    random_start,
)

STEPS = 8
NUDGE = 0.01  # breaks exact ties the same way in both solvers


def python_thinking(game, bot, kind: str, timing: str):
    """The package's own Leduc code."""
    if kind == "simple":
        if timing == "once":
            return think_simple(game, bot, [STEPS])[STEPS]
        return think_every_move(game, [bot], STEPS)[0]
    if timing == "once":
        return think_resolving(game, [bot], [STEPS])[STEPS][0]
    return think_resolving_every_move(game, [bot], STEPS)[0]


@pytest.mark.parametrize("ranks", [3, 5])
@pytest.mark.parametrize("timing", TIMINGS)
@pytest.mark.parametrize("kind", ["simple", "resolving"])
def test_leduc_matches_the_python_solver(ranks, kind, timing):
    game, fast = make_leduc(ranks), FastGame("leduc", ranks)
    bot = average_strategy(train(game, start_training(game, seed=3), 10))
    expected = python_thinking(game, bot, kind, timing)
    found = fast.think(to_fast(game, bot), kind, timing, [2, STEPS])
    np.testing.assert_allclose(found.strategies[-1], to_fast(game, expected), atol=1e-9)
    safe = kind != "simple"
    if timing == "once":
        cost = thinking_positions_per_hand(game, bot, STEPS, safe)
    else:
        cost = thinking_positions_every_move(game, expected, STEPS, safe)
    assert found.positions_per_hand[-1] == pytest.approx(cost, rel=1e-9)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
@pytest.mark.parametrize("timing", TIMINGS)
@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_matches_the_plain_solver(family, size, kind, timing):
    fast, game, root, matching = both_ways(family, size)
    nudge = 0.0 if family == "leduc" else NUDGE  # suits would split it, and Leduc has no ties
    bot = fast.train([6], random_start(fast, 4))[0]
    plain = Thinking(
        root,
        matching.to_openspiel(bot),
        kind,
        timing == "every_move",
        STEPS,
        opening_is_over(family),
        nudge,
    )
    found = fast.think(bot, kind, timing, [STEPS], nudge)
    # hands that never get somewhere may still differ there, so losses are compared
    loss = openspiel_loss(game, root, plain.played)
    assert found.losses[0] == pytest.approx(loss, abs=1e-9)
    if family != "leduc":  # OpenSpiel counts both suits
        assert found.positions_per_hand[0] == pytest.approx(plain.positions_per_hand(), rel=1e-9)


@pytest.mark.parametrize("kind", ["resolving", "max_margin"])
def test_a_tie_at_the_door_is_not_decided_by_rounding(kind):
    """After very little training and thinking, a last plan can be even play for every hand that
    matters. The opponent then wins exactly what it was promised."""
    fast, game, root, matching = both_ways("leduc", 3)
    bot = fast.train([3], random_start(fast, 1))[0]
    plain = Thinking(root, matching.to_openspiel(bot), kind, True, 4, opening_is_over("leduc"))
    found = fast.think(bot, kind, "every_move", [4])
    assert largest_gap(plain.played, matching.to_openspiel(found.strategies[0])) < 1e-9
    assert found.losses[0] == pytest.approx(openspiel_loss(game, root, plain.played), abs=1e-12)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
@pytest.mark.parametrize("timing", TIMINGS)
@pytest.mark.parametrize("kind", ["resolving", "max_margin"])
def test_safe_thinking_never_raises_the_loss_when_solved_well(family, size, kind, timing):
    fast = both_ways(family, size).fast
    for bot in fast.train([2, 40], random_start(fast, 6)):
        after = fast.think(bot, kind, timing, [2**14]).losses[0]
        assert after <= fast.loss(bot) + 1e-6


def test_simple_thinking_can_backfire():
    fast = FastGame("leduc", 3)
    bot = fast.train([256], random_start(fast, 6))[0]
    assert fast.think(bot, "simple", "once", [1024]).losses[0] > 5 * fast.loss(bot)


@pytest.mark.parametrize("timing", TIMINGS)
@pytest.mark.parametrize("kind", KINDS)
def test_nothing_is_left_over_from_the_last_call(kind, timing):
    fast = FastGame("liars_dice", 3)
    bot, other = (fast.train([5], random_start(fast, seed))[0] for seed in (1, 2))
    alone = fast.think(bot, kind, timing, [4])
    fast.think(other, "max_margin", "every_move", [1, 3, 9], NUDGE)
    again = fast.think(bot, kind, timing, [2, 4, 8])
    np.testing.assert_array_equal(alone.strategies[0], again.strategies[1])
    assert alone.losses[0] == again.losses[1]
    assert alone.positions_per_hand[0] == again.positions_per_hand[1]


def test_thinking_only_changes_what_comes_after_the_opening():
    fast, _, _, matching = both_ways("goofspiel", 4)
    bot = fast.train([5], random_start(fast, 1))[0]
    first_card = slice(0, 8)  # four cards for each player
    for timing in TIMINGS:
        found = fast.think(bot, "resolving", timing, [16]).strategies[0]
        np.testing.assert_array_equal(found[first_card], bot[first_card])
        assert not np.allclose(found, bot)
        assert is_strategy(fast, found)


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
@pytest.mark.parametrize("settings", [OneStepSettings(), OneStepSettings(1.0, 0.1)])
def test_the_one_step_update_matches_brute_force(family, size, settings):
    fast, _, root, matching = both_ways(family, size)
    bot = fast.train([7], random_start(fast, 8))[0]
    plain, over = matching.to_openspiel(bot), opening_is_over(family)
    found = fast.one_step(bot, [1, 2], settings)
    largest = LARGEST_PAYOFF[family]
    for playouts, strategy, limit in ((1, 0, 1e-8), (2, 1, 2e-5), (None, 2, 1e-9)):
        expected = one_step(root, plain, *settings, largest, over, playouts)
        assert largest_gap(expected, matching.to_openspiel(found.strategies[strategy])) < limit


def playout_positions(root, bot, played, over, playouts: int) -> float:
    """Positions per hand if every legal move of every own later decision gets some playouts.

    `bot` plays the hands out, and `played` is how the bot really plays now.
    """

    def length(spot, hidden: bool = False) -> float:
        shares = spot.weights if spot.chance else bot.get(spot.key, [])
        after = (
            p * length(c, spot.both_choose) for p, c in zip(shares, spot.children, strict=True)
        )
        return (0 if hidden else 1) + sum(after)

    places: dict[tuple, list[float]] = {}  # seat and what everyone saw -> weight, length, chance

    def go(spot, weight: float, chance: float, later: bool) -> None:
        later = later or over(spot)
        if later and spot.is_choice:
            place = places.setdefault((spot.player, spot.seen), [0.0, 0.0, 0.0])
            place[0] += weight
            place[1] += weight * sum(length(child, spot.both_choose) for child in spot.children)
            place[2] += chance
        for i, child in enumerate(spot.children):
            before, now = (
                spot.weights[i] if spot.chance else plan[spot.key][i] for plan in (bot, played)
            )
            go(child, weight * before, chance * now, later)

    go(root, 1.0, 1.0, False)
    seats = 2
    return sum(c * playouts * total / w for w, total, c in places.values() if w > 0) / seats


@pytest.mark.parametrize(("family", "size"), SMALL_GAMES)
def test_the_one_step_update_is_charged_for_its_playouts(family, size):
    fast, _, root, matching = both_ways(family, size)
    bot = fast.train([7], random_start(fast, 8))[0]
    found = fast.one_step(bot, [1, 64])
    for place, playouts in enumerate((1, 64)):
        played = matching.to_openspiel(found.strategies[place])
        over = opening_is_over(family)
        cost = playout_positions(root, matching.to_openspiel(bot), played, over, playouts)
        assert found.positions_per_hand[place] == pytest.approx(cost, rel=1e-9)


def test_many_playouts_come_close_to_exact_values():
    fast = FastGame("leduc", 5)
    bot = fast.train([20], random_start(fast, 8))[0]
    few, many, exact = fast.one_step(bot, [1, 4096]).losses
    assert abs(many - exact) < 1e-4 < abs(few - exact)


def test_large_steps_only_have_an_exact_version():
    fast = FastGame("leduc", 3)
    bot = fast.train([20], random_start(fast, 8))[0]
    big = OneStepSettings(step_size=50.0)
    assert len(fast.one_step(bot, [], big).losses) == 1
    with pytest.raises(RuntimeError):
        fast.one_step(bot, [1], big)


def test_unknown_kinds_and_timings_are_refused():
    fast = FastGame("leduc", 3)
    with pytest.raises(ValueError):
        fast.think(fast.random_play(), "telepathy", "once", [1])
    with pytest.raises(ValueError):
        fast.think(fast.random_play(), "simple", "sometimes", [1])
