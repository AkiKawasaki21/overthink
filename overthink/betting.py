"""Walks over one betting round, shared by training, thinking and scoring.

Every array ends in a `hand` axis and may have extra leading axes, so the same code
handles round one and every round-two position at once.
"""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np

from overthink.leduc import OUTCOMES, ROUND_TREE, End, Fold, Move

PARENT = {
    result.node: index
    for index, node in enumerate(ROUND_TREE)
    for result in node.results
    if isinstance(result, Move)
}


def nodes_from(root: int) -> tuple[int, ...]:
    """The node `root` and every decision that can follow it, parents first."""
    found = [root]
    for index in range(root + 1, len(ROUND_TREE)):
        if PARENT[index] in found:
            found.append(index)
    return tuple(found)


def last_own_node(index: int) -> int | None:
    """Where the player who acts at `index` last made a decision, or None if this is its first
    one in the round."""
    above = index
    while above != 0:
        above = PARENT[above]
        if ROUND_TREE[above].player == ROUND_TREE[index].player:
            return above
    return None


class Reach(NamedTuple):
    """How likely each player's own choices lead to each node and round ending.

    Nodes and endings that cannot follow the walk's first node hold None.
    """

    nodes: tuple
    ends: tuple


def walk_down(player: int, strategy: Sequence, start: np.ndarray, root: int = 0) -> Reach:
    """Reach of one player's hands at `root` and below it, given their strategy."""
    nodes: dict[int, np.ndarray] = {root: start}
    ends: dict[int, np.ndarray] = {}
    for index in nodes_from(root):
        node = ROUND_TREE[index]
        for action, result in enumerate(node.results):
            here = nodes[index]
            after = here * strategy[index][action] if node.player == player else here
            if isinstance(result, Move):
                nodes[result.node] = after
            elif isinstance(result, End):
                ends[result.outcome] = after
    return Reach(
        tuple(nodes.get(index) for index in range(len(ROUND_TREE))),
        tuple(ends.get(outcome) for outcome in range(OUTCOMES)),
    )


def reach_after(reach: Reach, strategy: Sequence, player: int, index: int, action: int):
    """Reach of `player` once `action` is taken at node `index`."""
    if ROUND_TREE[index].player != player:
        return reach.nodes[index]
    return reach.nodes[index] * strategy[index][action]


def mix(probabilities: np.ndarray, action_values: np.ndarray) -> np.ndarray:
    """Value of a decision when playing the given probabilities."""
    return (probabilities * action_values).sum(axis=0)


def walk_up(
    player: int,
    decide: Callable[[int, np.ndarray], np.ndarray],
    fold_value: Callable[[Fold, int, int], np.ndarray],
    end_value: Callable[[End, int, int], np.ndarray],
    root: int = 0,
) -> tuple[list, list]:
    """Values for `player` at `root` and below it, from the last decision to the first.

    `decide(index, action_values)` turns the player's own action values into a node
    value. At the opponent's nodes the branches simply add up, because the opponent's
    probabilities are already inside the reach used by the leaf values.
    """
    values: dict[int, np.ndarray] = {}
    action_values: dict[int, np.ndarray] = {}
    for index in reversed(nodes_from(root)):
        node = ROUND_TREE[index]
        branches: list[np.ndarray] = []
        for action, result in enumerate(node.results):
            if isinstance(result, Move):
                branches.append(values[result.node])
            elif isinstance(result, Fold):
                branches.append(fold_value(result, index, action))
            else:
                branches.append(end_value(result, index, action))
        stacked = np.stack(branches)
        action_values[index] = stacked
        own = node.player == player
        values[index] = decide(index, stacked) if own else stacked.sum(axis=0)
    order = range(len(ROUND_TREE))
    return [values.get(index) for index in order], [action_values.get(index) for index in order]
