"""Checks of perfect play by linear programming."""

import pytest

from overthink.fast import FastGame
from overthink.leduc import make_leduc
from overthink.leduc_layout import to_fast
from overthink.linear import solve
from overthink.score import best_response_values

KNOWN_VALUE = -0.0856064  # of 3-rank Leduc for the first player


def test_the_value_of_leduc_is_the_known_one():
    assert solve(make_leduc(3)).value == pytest.approx(KNOWN_VALUE, abs=1e-6)


@pytest.mark.parametrize("ranks", [3, 5, 8])
def test_nobody_can_win_against_perfect_play(ranks):
    game = make_leduc(ranks)
    perfect = solve(game)
    first, second = best_response_values(game, perfect.strategy)
    assert first == pytest.approx(perfect.value, abs=1e-9)
    assert second == pytest.approx(-perfect.value, abs=1e-9)
    assert FastGame("leduc", ranks).loss(to_fast(game, perfect.strategy)) < 1e-9
