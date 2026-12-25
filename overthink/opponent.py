"""What a perfect opponent does against a Leduc bot in round one, hand by hand."""

from typing import NamedTuple

import numpy as np

from overthink.betting import walk_down
from overthink.leduc import Leduc, Strategy
from overthink.values import round_one_values, round_two_start_reach, round_two_values

FIRST, SECOND = 0, 1  # the players
# places and moves in round one, see ROUND_TREE
OPENING, AFTER_CHECK, AFTER_RERAISE = 0, 1, 4
CHECK, RAISE, CALL = 0, 1, 1


class Lies(NamedTuple):
    """How often each hand, weakest first, tells the other player the opposite of the truth.

    That is, if a weak hand does the first or a strong hand does the second.
    """

    raises_and_calls: np.ndarray  # the first player raises, then calls a re-raise
    checks_back: np.ndarray  # the second player answers a check with a check


def habit(bot: Strategy) -> Lies:
    """How often the bot itself does this."""
    raises, calls = bot.round1[OPENING][RAISE], bot.round1[AFTER_RERAISE][CALL]
    return Lies(raises * calls, bot.round1[AFTER_CHECK][CHECK])


def best_moves(game: Leduc, bot: Strategy, player: int) -> tuple[np.ndarray, dict]:
    """The winnings of each hand of a perfect player against `bot`, and at each of its places in
    round one which move is best for each hand: [place][hand]."""
    moves: dict[int, np.ndarray] = {}

    def remember_best(place: int, values: np.ndarray) -> np.ndarray:
        moves[place] = values.argmax(axis=0)
        return values.max(axis=0)

    def best(_place: int, values: np.ndarray) -> np.ndarray:
        return values.max(axis=0)

    other = 1 - player
    first = walk_down(other, bot.round1, np.ones(game.ranks))
    second = walk_down(other, bot.round2, round_two_start_reach(game, first))
    later, _ = round_two_values(game, player, bot.round2, second, best)
    wins, _ = round_one_values(game, player, bot.round1, first, remember_best, later[0])
    return wins[0], moves


def perfect_lies(game: Leduc, bot: Strategy) -> Lies:
    """What a perfect opponent does against the bot: always or never for each hand."""
    _, first = best_moves(game, bot, FIRST)
    _, second = best_moves(game, bot, SECOND)
    both = (first[OPENING] == RAISE) & (first[AFTER_RERAISE] == CALL)
    return Lies(both.astype(float), (second[AFTER_CHECK] == CHECK).astype(float))
