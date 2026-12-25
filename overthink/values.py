"""Hand values in each betting round, against a fixed opponent reach."""

from collections.abc import Callable, Sequence

import numpy as np

from overthink.betting import Reach, reach_after, walk_up
from overthink.leduc import ANTE, RAISE_SIZES, RAISES_AT_END, Leduc


def _apply(matrix: np.ndarray, reach: np.ndarray) -> np.ndarray:
    """`matrix` times `reach` for every situation. Three axes of reach mean one bot."""
    if reach.ndim <= 3:
        return np.matmul(matrix, reach[..., None])[..., 0]
    # with many bots it is several times faster to do each public card in one go
    by_card = np.moveaxis(reach, -2, 0)
    flat = by_card.reshape(len(matrix), -1, matrix.shape[-1])
    out = np.matmul(flat, matrix.transpose(0, 2, 1)).reshape(by_card.shape)
    return np.moveaxis(out, 0, -2)


def _sign(player: int, loser: int) -> int:
    return -1 if player == loser else 1


def round_two_values(
    game: Leduc,
    player: int,
    opponent_plan: Sequence,
    opponent: Reach,
    decide: Callable,
    root: int = 0,
) -> tuple[list, list]:
    """Values in every round-two position. Arrays end in [outcome, public, hand]."""
    stakes = game.stakes[:, None, None]

    def reach(index, action):
        return reach_after(opponent, opponent_plan, 1 - player, index, action)

    def fold_value(fold, index, action):
        paid = stakes + RAISE_SIZES[1] * fold.raises_paid
        sign = _sign(player, fold.loser)
        return sign * paid * _apply(game.deal_with_public, reach(index, action))

    def end_value(end, index, action):
        paid = stakes + RAISE_SIZES[1] * RAISES_AT_END[end.outcome]
        return paid * _apply(game.showdown, reach(index, action))

    return walk_up(player, decide, fold_value, end_value, root)


def round_one_values(
    game: Leduc,
    player: int,
    opponent_plan: Sequence,
    opponent: Reach,
    decide: Callable,
    round_two_start: np.ndarray,
) -> tuple[list, list]:
    """Values in round one, given values at the start of each round-two position."""
    after_public_card = round_two_start.sum(axis=1)

    def fold_value(fold, index, action):
        paid = ANTE + RAISE_SIZES[0] * fold.raises_paid
        reach = reach_after(opponent, opponent_plan, 1 - player, index, action)
        return _sign(player, fold.loser) * paid * _apply(game.deal, reach)

    def end_value(end, index, action):
        return after_public_card[end.outcome]

    return walk_up(player, decide, fold_value, end_value)


def round_two_start_reach(game: Leduc, reach: Reach) -> np.ndarray:
    """Copy round-one ending reach to every public card: [outcome, public, hand]."""
    ends = np.stack(reach.ends)[:, None, :]
    return np.broadcast_to(ends, (len(reach.ends), game.ranks, game.ranks))
