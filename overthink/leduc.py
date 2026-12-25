"""Leduc poker with any number of card ranks, two suits and fixed bets.

Each player antes 1 and gets one private card. After a betting round, one public
card is dealt and a second betting round follows. Bets are 2, then 4, with at most
two raises a round. A pair with the public card wins, otherwise the higher rank does.

Suits never matter, so a hand is stored as its rank. Chance is folded into the
payoff matrices, which makes both players' values symmetric:
`deal[mine, theirs]` and `showdown[public, mine, theirs]`.
"""

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

SUITS = 2
ANTE = 1
RAISE_SIZES = (2, 4)
MIN_RANKS = 2


class Fold(NamedTuple):
    """The hand ends. `raises_paid` counts raises the loser had already matched."""

    loser: int
    raises_paid: int


class End(NamedTuple):
    """The betting round ends with both players having paid the same amount."""

    outcome: int


class Move(NamedTuple):
    """Play continues at another node of the same betting round."""

    node: int


class Node(NamedTuple):
    """One decision: who acts, and what each action leads to."""

    player: int
    results: tuple


# Both betting rounds share this shape. Children always come after their parent.
ROUND_TREE = (
    Node(0, (Move(1), Move(2))),  # start: check or raise
    Node(1, (End(0), Move(3))),  # after a check
    Node(1, (Fold(1, 0), End(1), Move(4))),  # after a raise
    Node(0, (Fold(0, 0), End(2), Move(5))),  # after check, raise
    Node(0, (Fold(0, 1), End(3))),  # after raise, raise
    Node(1, (Fold(1, 1), End(4))),  # after check, raise, raise
)
RAISES_AT_END = (0, 1, 1, 2, 2)
OUTCOMES = len(RAISES_AT_END)


class Strategy(NamedTuple):
    """Numbers for every node and action of both rounds.

    round1[node] has shape [action, hand].
    round2[node] has shape [action, round-one outcome, public rank, hand].
    """

    round1: tuple
    round2: tuple


@dataclass(frozen=True)
class Leduc:
    """Chance and payoffs for one deck size."""

    ranks: int
    deal: np.ndarray
    deal_with_public: np.ndarray
    showdown: np.ndarray
    stakes: np.ndarray


def make_leduc(ranks: int) -> Leduc:
    """Build Leduc poker with `ranks` card ranks and two suits."""
    if ranks < MIN_RANKS:
        raise ValueError(f"need at least {MIN_RANKS} ranks, got {ranks}")
    cards = SUITS * ranks
    same = np.eye(ranks)
    copies = SUITS * (SUITS - same)
    deal = copies / (cards * (cards - 1))

    public, mine, theirs = np.ogrid[:ranks, :ranks, :ranks]
    copies_left = SUITS - (public == mine) * 1.0 - (public == theirs) * 1.0
    deal_with_public = deal * np.maximum(copies_left, 0.0) / (cards - 2)

    strength_mine = np.where(mine == public, ranks, mine)
    strength_theirs = np.where(theirs == public, ranks, theirs)
    showdown = deal_with_public * np.sign(strength_mine - strength_theirs)

    stakes = ANTE + RAISE_SIZES[0] * np.array(RAISES_AT_END, dtype=float)
    return Leduc(ranks, deal, deal_with_public, showdown, stakes)


def round_shapes(game: Leduc) -> Strategy:
    """Array shapes for each node, in the same layout as a strategy."""
    round1 = tuple((len(node.results), game.ranks) for node in ROUND_TREE)
    round2 = tuple((len(node.results), OUTCOMES, game.ranks, game.ranks) for node in ROUND_TREE)
    return Strategy(round1, round2)
