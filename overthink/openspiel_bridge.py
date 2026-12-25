"""Second opinions from OpenSpiel for standard three-rank Leduc."""

from collections.abc import Iterable

import pyspiel
from open_spiel.python import policy as policy_lib

from overthink.leduc import ROUND_TREE, SUITS, End, Fold, Move, Strategy

FOLD, CALL, RAISE = 0, 1, 2
PRIVATE_DEALS = 2


def _action_ids(node) -> list[int]:
    facing_raise = isinstance(node.results[0], Fold)
    first = FOLD if facing_raise else CALL
    return [first + offset for offset in range(len(node.results))]


def _locate(history: list[int]):
    """Turn an OpenSpiel history into (round, node, hands, outcome, public rank)."""
    hands = [card // SUITS for card in history[:PRIVATE_DEALS]]
    node, outcome, public = 0, None, None
    rest = iter(history[PRIVATE_DEALS:])
    for action in rest:
        result = ROUND_TREE[node].results[_action_ids(ROUND_TREE[node]).index(action)]
        if isinstance(result, Move):
            node = result.node
        elif isinstance(result, End) and outcome is None:
            outcome, node = result.outcome, 0
            public = next(rest) // SUITS
    return node, hands, outcome, public


def to_openspiel(strategy: Strategy) -> policy_lib.TabularPolicy:
    """Copy one of our three-rank strategies into an OpenSpiel policy."""
    game = pyspiel.load_game("leduc_poker")
    tabular = policy_lib.TabularPolicy(game)
    for state in tabular.states:
        node, hands, outcome, public = _locate(state.history())
        hand = hands[state.current_player()]
        if outcome is None:
            probabilities = strategy.round1[node][:, hand]
        else:
            probabilities = strategy.round2[node][:, outcome, public, hand]
        row = tabular.policy_for_key(state.information_state_string())
        row[:] = 0.0
        for action, probability in zip(_action_ids(ROUND_TREE[node]), probabilities, strict=True):
            row[action] = probability
    return tabular


def openspiel_loss(strategy: Strategy) -> float:
    """OpenSpiel's exact loss per hand for one of our strategies."""
    tabular = to_openspiel(strategy)
    game = tabular.game
    pairs = policy_lib.python_policy_to_pyspiel_policy(tabular)
    return pyspiel.nash_conv(game, pairs) / game.num_players()


def openspiel_cfr_plus_losses(passes: Iterable[int]) -> dict[int, float]:
    """Loss per hand of OpenSpiel's own CFR+ after each number of passes."""
    wanted = set(passes)
    game = pyspiel.load_game("leduc_poker")
    solver = pyspiel.CFRPlusSolver(game)
    losses = {}
    for count in range(1, max(wanted) + 1):
        solver.evaluate_and_update_policy()
        if count in wanted:
            average = solver.average_policy()
            losses[count] = pyspiel.nash_conv(game, average) / game.num_players()
    return losses
