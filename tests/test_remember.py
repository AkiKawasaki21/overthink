"""Checks of the cost of remembering every plan, and of the count of arithmetic."""

from collections import Counter

import pytest

from overthink.cost import positions_per_plan
from overthink.fast import FastGame
from overthink.leduc import OUTCOMES, make_leduc
from overthink.plain_games import opening_is_over
from overthink.plain_thinking import Thinking, count_positions
from overthink.remember import arithmetic_per_position, cost_of_all_plans, every_plan
from tests.fast_games import both_ways, random_bot

OPENING = {"liars_dice": 3 * 3, "goofspiel": 1}  # positions before the bot may think


@pytest.mark.parametrize(("family", "size"), [("liars_dice", 3), ("goofspiel", 4)])
def test_one_plan_at_the_end_of_the_opening_covers_the_rest_of_the_game(family, size):
    fast = both_ways(family, size).fast
    after = fast.positions - OPENING[family]
    assert cost_of_all_plans(family, size, "simple", "once", 1) == 2 * after


@pytest.mark.parametrize(("family", "size"), [("liars_dice", 3), ("goofspiel", 4)])
@pytest.mark.parametrize("timing", ["once", "every_move"])
def test_every_plan_is_one_that_the_plain_solver_makes(family, size, timing):
    fast, _, root, matching = both_ways(family, size)
    bot = matching.to_openspiel(fast.random_play())
    made = Thinking(root, bot, "simple", timing == "every_move", 1, opening_is_over(family)).plans
    expected = Counter((s[0][0].seen, count_positions(s), len(s)) for s in made)
    assert Counter(every_plan(family, size, timing)) == expected


class Recorder(Thinking):
    """Also keeps what every plan says, by seat and by what everyone had seen."""

    def __init__(self, *arguments) -> None:
        self.said: dict = {}
        super().__init__(*arguments)

    def _follow(self, starts, seat, plan):
        self.said[seat, starts[0][0].seen] = plan
        super()._follow(starts, seat, plan)


@pytest.mark.parametrize(("kind", "same"), [("simple", True), ("resolving", False)])
def test_in_goofspiel_a_simple_plan_serves_both_seats(kind, same):
    fast, _, root, matching = both_ways("goofspiel", 4)
    bot = matching.to_openspiel(random_bot(fast, 1))
    said = Recorder(root, bot, kind, True, 8, opening_is_over("goofspiel")).said
    places = {seen for _, seen in said}
    assert len(said) == 2 * len(places) > 6  # the first plans, and later ones too
    assert all((said[0, seen] == said[1, seen]) is same for seen in places)


def test_leduc_counts_every_ending_of_round_one_and_public_card():
    game = make_leduc(5)
    once = cost_of_all_plans("leduc", 5, "simple", "once", 64)
    assert once == OUTCOMES * 5 * positions_per_plan(game, 64)
    # a safe plan protects only the seat that made it, so each seat needs its own
    safe = cost_of_all_plans("leduc", 5, "resolving", "once", 64)
    assert safe == 2 * OUTCOMES * 5 * positions_per_plan(game, 64, safe=True)
    assert cost_of_all_plans("leduc", 5, "simple", "every_move", 64) > once


@pytest.mark.parametrize(("family", "size"), [("leduc", 3), ("liars_dice", 3), ("goofspiel", 4)])
def test_a_safe_plan_costs_a_little_more(family, size):
    for timing in ("once", "every_move"):
        plain, safe = (
            cost_of_all_plans(family, size, kind, timing, 1024) for kind in ("simple", "resolving")
        )
        shared = timing == "once" or family == "goofspiel"  # one simple plan serves both seats
        seats = 2 if shared else 1
        assert seats < safe / plain < 2.5 * seats


def test_arithmetic_for_a_game_small_enough_to_count_by_hand():
    game = FastGame("liars_dice", 3)
    ends = int((game.nodes[:, 0] == 3).sum())
    choices = game.nodes[game.nodes[:, 1] >= 0]
    own = 10 * int((choices[:, 3] * 3).sum())
    other = int(((choices[:, 3] - 1) * 3).sum())
    expected = (own + other + 2 * 2 * 9 * ends) / (2 * game.positions)
    assert arithmetic_per_position(game) == pytest.approx(expected)


@pytest.mark.parametrize(("family", "size"), [("leduc", 3), ("leduc", 13), ("goofspiel", 4)])
def test_a_position_takes_only_a_little_arithmetic(family, size):
    assert 1 < arithmetic_per_position(FastGame(family, size)) < 20
