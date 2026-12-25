"""Moves strategies between the fast solver and OpenSpiel, by playing through both games."""

from typing import NamedTuple

import numpy as np

from overthink.fast import FastGame
from overthink.plain_games import SUITS, Bot, Spot

HIDDEN, REVEAL = 1, 2  # kinds of node, see solver/game.hpp


class Place(NamedTuple):
    """Where one situation's chances are in a flat strategy."""

    offset: int
    hands: int
    hand: int
    actions: int


class Matching:
    """Which numbers of the fast solver belong to which of OpenSpiel's situations."""

    def __init__(self, fast: FastGame, root: Spot) -> None:
        self.fast = fast
        self.children: list[list[int]] = [[] for _ in fast.nodes]
        for index, node in enumerate(fast.nodes):
            if node[2] >= 0:
                self.children[node[2]].append(index)
        self.places: dict[str, Place] = {}
        begin = [0, 0] if fast.family == "goofspiel" else []
        self._go(root, 0, begin, [])

    def _go(self, spot: Spot, index: int, hands: list[int], cards: list[int]) -> None:
        if spot.terminal:
            return
        if spot.chance:
            for move, child in zip(spot.moves, spot.children, strict=True):
                dealt = move // SUITS if self.fast.family == "leduc" else move
                if len(hands) < 2:
                    self._go(child, index, [*hands, dealt], cards)
                else:  # Leduc's public card
                    self._go(child, self.children[index][dealt], hands, cards)
            return
        kind, player, _parent, actions, first, second, offset = self.fast.nodes[index]
        if (player, actions) != (spot.player, len(spot.moves)):
            raise ValueError(f"the two games differ at {spot.key}")
        count = int((first, second)[player])
        self.places[spot.key] = Place(int(offset), count, hands[player], int(actions))
        for i, (move, child) in enumerate(zip(spot.moves, spot.children, strict=True)):
            if kind == HIDDEN:
                after = [*hands]
                after[player] = hands[player] * int(actions) + i
                self._go(child, self._after_card(index, [*cards, move]), after, [*cards, move])
            else:
                self._go(child, self.children[index][i], hands, cards)

    def _after_card(self, index: int, cards: list[int]) -> int:
        """The node after a card played face down. Once both have played, all see who won."""
        after = self.children[index][0]
        if self.fast.nodes[after][0] != REVEAL:
            return after
        first, second = cards[-2:]
        return self.children[after][0 if first > second else 1 if first == second else 2]

    def to_openspiel(self, flat: np.ndarray) -> dict[str, list[float]]:
        """A flat strategy as chances for each of OpenSpiel's situations."""
        return {
            key: [float(flat[p.offset + a * p.hands + p.hand]) for a in range(p.actions)]
            for key, p in self.places.items()
        }

    def to_flat(self, bot: Bot) -> np.ndarray:
        """The other way around."""
        flat = np.zeros(self.fast.strategy_size)
        for key, p in self.places.items():
            for a, chance in enumerate(bot[key]):
                flat[p.offset + a * p.hands + p.hand] = chance
        return flat
