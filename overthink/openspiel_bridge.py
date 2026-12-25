"""Second opinions from OpenSpiel.

Its `leduc_poker` has three ranks. Its general poker engine, `universal_poker`, plays
the same rules with up to 13 ranks.
"""

from collections.abc import Iterable

import pyspiel
from open_spiel.python import policy as policy_lib

from overthink.leduc import ROUND_TREE, SUITS, End, Fold, Move, Strategy

FOLD, CALL = 0, 1
PRIVATE_DEALS = 2
STANDARD_RANKS = 3
MAX_OPENSPIEL_RANKS = 13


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


def load_leduc(ranks: int) -> pyspiel.Game:
    """OpenSpiel's version of Leduc with this many ranks."""
    if ranks == STANDARD_RANKS:
        return pyspiel.load_game("leduc_poker")
    if ranks > MAX_OPENSPIEL_RANKS:
        raise ValueError(f"OpenSpiel stops at {MAX_OPENSPIEL_RANKS} ranks, got {ranks}")
    return pyspiel.load_game(
        "universal_poker(betting=limit,numPlayers=2,numRounds=2,blind=1 1,raiseSize=2 4,"
        "firstPlayer=1 1,maxRaises=2 2,numSuits=2,numHoleCards=1,numBoardCards=0 1,"
        f"stack=100 100,numRanks={ranks})"
    )


def openspiel_random_play_loss(ranks: int) -> float:
    """OpenSpiel's exact loss per hand when every action is equally likely."""
    game = load_leduc(ranks)
    return pyspiel.nash_conv(game, pyspiel.UniformRandomPolicy(game)) / game.num_players()


def openspiel_cfr_plus_losses(passes: Iterable[int], ranks: int = 3) -> dict[int, float]:
    """Loss per hand of OpenSpiel's own CFR+ after each number of passes."""
    wanted = set(passes)
    game = load_leduc(ranks)
    solver = pyspiel.CFRPlusSolver(game)
    losses = {}
    for count in range(1, max(wanted) + 1):
        solver.evaluate_and_update_policy()
        if count in wanted:
            average = solver.average_policy()
            losses[count] = pyspiel.nash_conv(game, average) / game.num_players()
    return losses
