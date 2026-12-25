"""Perfect play in Leduc by linear programming, as a second opinion on the fast solver.

The first player picks how often to play every sequence of its own moves. The program looks
for the plan that wins the most against the second player's best reply. The best reply itself
comes out as the prices of the constraints. Nothing is trained, so locked sizes are allowed.
"""

from collections.abc import Iterator
from typing import NamedTuple

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_array

from overthink.leduc import (
    ANTE,
    RAISE_SIZES,
    RAISES_AT_END,
    ROUND_TREE,
    End,
    Fold,
    Leduc,
    Move,
    Strategy,
    round_shapes,
)

Last = tuple[int, int] | None  # a player's last own move (decision, action), None before any


class Perfect(NamedTuple):
    """What perfect play wins for the first player, and how both play it."""

    value: float
    strategy: Strategy


class Decision(NamedTuple):
    """One betting node in one situation, and the last own move of each player before it."""

    node: int
    outcome: int | None
    card: int | None
    last: tuple[Last, Last]


class Ending(NamedTuple):
    """Where a hand ends: the last own move of each player, and what each pair of hands pays."""

    last: tuple[Last, Last]
    payoff: np.ndarray  # [first hand, second hand], chance included


def _walk(game: Leduc) -> tuple[list[Decision], list[Ending]]:
    """Every decision and every ending of the game."""
    decisions: list[Decision] = []
    endings: list[Ending] = []

    def go(here: Decision) -> None:
        index = len(decisions)
        decisions.append(here)
        node = ROUND_TREE[here.node]
        second_round = here.card is not None
        deal = game.deal_with_public[here.card] if second_round else game.deal
        paid = game.stakes[here.outcome] if second_round else ANTE
        for action, result in enumerate(node.results):
            last = (
                ((index, action), here.last[1])
                if node.player == 0
                else (here.last[0], (index, action))
            )
            if isinstance(result, Move):
                go(here._replace(node=result.node, last=last))
            elif isinstance(result, Fold):
                lost = paid + RAISE_SIZES[second_round] * result.raises_paid
                endings.append(Ending(last, deal * (-lost if result.loser == 0 else lost)))
            elif isinstance(result, End) and second_round:
                won = paid + RAISE_SIZES[1] * RAISES_AT_END[result.outcome]
                endings.append(Ending(last, game.showdown[here.card] * won))
            else:
                for card in range(game.ranks):
                    go(Decision(0, result.outcome, card, last))

    go(Decision(0, None, None, (None, None)))
    return decisions, endings


class _Numbering:
    """Gives every (decision, action, hand) of one player a column, and every (decision, hand)."""

    def __init__(self, decisions: list[Decision], player: int, ranks: int) -> None:
        self.ranks = ranks
        self.own = [i for i, d in enumerate(decisions) if ROUND_TREE[d.node].player == player]
        self.moves: dict[tuple[int, int], int] = {}
        for i in self.own:
            for action in range(len(ROUND_TREE[decisions[i].node].results)):
                self.moves[i, action] = len(self.moves) * ranks
        self.places = {i: n * ranks for n, i in enumerate(self.own)}

    def column(self, move: Last) -> int:
        """Where the numbers of a move start."""
        if move is None:
            raise ValueError("every hand ends after a move of both players")
        return self.moves[move]

    @property
    def sequences(self) -> int:
        return len(self.moves) * self.ranks

    @property
    def situations(self) -> int:
        return len(self.places) * self.ranks


def _flow(decisions: list[Decision], player: int, names: _Numbering) -> Iterator[tuple]:
    """(situation, sequence, sign): what is played at a decision adds up to what led there."""
    for i in names.own:
        for hand in range(names.ranks):
            row = names.places[i] + hand
            for action in range(len(ROUND_TREE[decisions[i].node].results)):
                yield row, names.moves[i, action] + hand, 1.0
            last = decisions[i].last[player]
            if last is not None:
                yield row, names.moves[last] + hand, -1.0


def _first_situations(decisions: list[Decision], player: int, names: _Numbering) -> np.ndarray:
    """1 for situations that nothing of the player's own comes before."""
    marks = np.zeros(names.situations)
    for i in names.own:
        if decisions[i].last[player] is None:
            marks[names.places[i] : names.places[i] + names.ranks] = 1.0
    return marks


def _sparse(entries: list[tuple], rows: int, columns: int) -> coo_array:
    row, column, value = (np.array(part) for part in zip(*entries, strict=True))
    return coo_array((value, (row, column)), shape=(rows, columns))


def solve(game: Leduc) -> Perfect:
    """Perfect play for both players."""
    decisions, endings = _walk(game)
    first, second = (_Numbering(decisions, player, game.ranks) for player in (0, 1))
    # variables: the first player's sequences, then what each situation of the second is worth
    size = first.sequences + second.situations
    # one limit for each move of the second player: a situation is worth at most what it wins
    limits: list[tuple[int, int, float]] = []
    for ending in endings:
        rows, columns = np.nonzero(ending.payoff.T)
        mine, theirs = first.column(ending.last[0]), second.column(ending.last[1])
        limits += zip(theirs + rows, mine + columns, -ending.payoff.T[rows, columns], strict=True)
    for situation, sequence, sign in _flow(decisions, 1, second):
        limits.append((sequence, first.sequences + situation, sign))
    flow = list(_flow(decisions, 0, first))
    goal = np.zeros(size)
    goal[first.sequences :] = -_first_situations(decisions, 1, second)
    found = linprog(
        goal,
        A_ub=_sparse(limits, second.sequences, size),
        b_ub=np.zeros(second.sequences),
        A_eq=_sparse(flow, first.situations, size),
        b_eq=_first_situations(decisions, 0, first),
        bounds=[(0, None)] * first.sequences + [(None, None)] * second.situations,
        method="highs",
    )
    if not found.success:
        raise RuntimeError(f"linear programming failed: {found.message}")
    plans = (found.x[: first.sequences], -found.ineqlin.marginals)
    return Perfect(-found.fun, _to_strategy(game, decisions, (first, second), plans))


def _to_strategy(game: Leduc, decisions, names, plans) -> Strategy:
    """How often sequences are played, as chances at each decision."""
    shapes = round_shapes(game)
    made = Strategy(
        tuple(np.zeros(shape) for shape in shapes.round1),
        tuple(np.zeros(shape) for shape in shapes.round2),
    )
    for i, here in enumerate(decisions):
        player = ROUND_TREE[here.node].player
        count = len(ROUND_TREE[here.node].results)
        starts = [names[player].moves[i, action] for action in range(count)]
        weights = np.array([plans[player][s : s + game.ranks] for s in starts]).clip(min=0.0)
        total = weights.sum(axis=0)
        chances = np.divide(weights, total, out=np.full_like(weights, 1 / count), where=total > 0)
        if here.card is None:
            made.round1[here.node][...] = chances
        else:
            made.round2[here.node][:, here.outcome, here.card] = chances
    return made
