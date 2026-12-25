"""A second solver, written as plainly as possible, on OpenSpiel's own games.

It shares nothing with the fast solver. OpenSpiel deals the cards and knows the rules, every
history is visited one by one, and a strategy is a dictionary from OpenSpiel's text for what a
player knows to a list of chances. It is slow, so it only checks short runs.
"""

from collections.abc import Callable, Iterable, Mapping

import pyspiel

from overthink.openspiel_bridge import load_leduc

PRIVATE_DEALS = 2
SUITS = 2
Bot = Mapping[str, list[float]]


class Spot:
    """One history of the game, with everything that can follow."""

    def __init__(self, state, family: str) -> None:
        self.terminal = state.is_terminal()
        self.chance = state.is_chance_node()
        self.player = -1 if self.terminal or self.chance else state.current_player()
        self.payoff = state.returns()[0] if self.terminal else 0.0
        self.known = [state.information_state_string(player) for player in (0, 1)]
        self.key = self.known[self.player] if self.player >= 0 else ""
        self.seen = seen_by_all(state, family)
        self.weights = [chance for _, chance in state.chance_outcomes()] if self.chance else []
        self.moves = [] if self.terminal else state.legal_actions()
        self.children = [Spot(state.child(move), family) for move in self.moves]
        # what tells hands apart: in Leduc the fast solver treats both suits as one card
        self.hand: list = self.known
        if family == "leduc":
            self.hand = [card // SUITS for card in state.history()[:PRIVATE_DEALS]]

    @property
    def is_choice(self) -> bool:
        """Whether a player has more than one legal move here."""
        return self.player >= 0 and len(self.children) > 1

    @property
    def both_choose(self) -> bool:
        """Whether the other player chooses next without seeing this choice."""
        return (
            self.is_choice and self.children[0].player == 1 and self.children[0].seen == self.seen
        )


# a history, its chance, and how likely each player was to play to it
Start = tuple[Spot, float, float, float]


def seen_by_all(state, family: str) -> tuple | None:
    """What everyone at the table knows, or None before the private deal is done."""
    history = state.history()
    if family == "goofspiel":
        rounds = [history[i : i + 2] for i in range(0, len(history) - 1, 2)]
        return tuple((first > second) - (first < second) for first, second in rounds)
    return tuple(history[PRIVATE_DEALS:]) if len(history) >= PRIVATE_DEALS else None


def load_game(family: str, size: int):
    """OpenSpiel's version of a game."""
    if family == "leduc":
        return load_leduc(size)
    if family == "liars_dice":
        return pyspiel.load_game(f"liars_dice(numdice=1,dice_sides={size})")
    if family == "goofspiel":
        settings = {"imp_info": True, "points_order": "descending", "num_cards": size}
        return pyspiel.load_game_as_turn_based("goofspiel", settings)
    raise ValueError(f"no plain version of {family}")


def first_spot(game, family: str) -> Spot:
    """The whole game, from its first position on."""
    return Spot(game.new_initial_state(), family)


def even(weights: Iterable[float]) -> list[float]:
    """Weights as chances. All zeros become even chances."""
    found = list(weights)
    total = sum(found)
    return [w / total if total > 0 else 1 / len(found) for w in found]


def openspiel_loss(game, root: Spot, bot: Bot) -> float:
    """OpenSpiel's exact loss per hand for a strategy."""
    table: dict[str, list[tuple[int, float]]] = {}

    def go(spot: Spot) -> None:
        if spot.player >= 0 and spot.key not in table:
            table[spot.key] = list(zip(spot.moves, bot[spot.key], strict=True))
        for child in spot.children:
            go(child)

    go(root)
    return pyspiel.nash_conv(game, pyspiel.TabularPolicy(table)) / 2


def best_values(starts: Iterable[Start], guest: int, bot: Bot) -> dict:
    """The most each hand of `guest` can win against `bot` from these histories on."""

    def best(histories: list[tuple[Spot, float]]) -> float:
        # every history that looks the same to the guest must meet before it chooses
        total, waiting = 0.0, list(histories)
        turns: dict[str, list[tuple[Spot, float]]] = {}
        while waiting:
            spot, weight = waiting.pop()
            if spot.terminal:
                total += weight * (spot.payoff if guest == 0 else -spot.payoff)
            elif spot.player == guest:
                turns.setdefault(spot.key, []).append((spot, weight))
            else:
                shares = spot.weights if spot.chance else bot[spot.key]
                waiting += [(c, weight * s) for c, s in zip(spot.children, shares, strict=True)]
        for group in turns.values():
            moves = range(len(group[0][0].children))
            total += max(best([(spot.children[i], w) for spot, w in group]) for i in moves)
        return total

    hands: dict = {}
    for spot, chance, *reach in starts:
        hands.setdefault(spot.hand[guest], []).append((spot, chance * reach[1 - guest]))
    return {hand: best(group) for hand, group in hands.items()}


def find_starts(
    begin: Iterable[Start], bot: Bot, wanted: Callable[[Spot], bool]
) -> dict[tuple, list[Start]]:
    """The first histories that are wanted, by what everyone has seen, if both play `bot`."""
    found: dict = {}

    def go(spot: Spot, chance: float, reach: tuple[float, ...]) -> None:
        if wanted(spot):
            found.setdefault(spot.seen, []).append((spot, chance, *reach))
            return
        shares = spot.weights if spot.chance else [1.0] * len(spot.children)
        for i, child in enumerate(spot.children):
            after = list(reach)
            if spot.player >= 0:
                after[spot.player] *= bot[spot.key][i]
            go(child, chance * shares[i], tuple(after))

    for spot, chance, *reach in begin:
        go(spot, chance, tuple(reach))
    return found


def opening_is_over(family: str) -> Callable[[Spot], bool]:
    """Whether a history is where the bot may first think."""

    def over(spot: Spot) -> bool:
        if spot.player < 0 or spot.seen is None:
            return False
        if family == "leduc":
            return _in_round_two(spot)
        return len(spot.seen) == 1 and (family != "goofspiel" or spot.player == 0)

    return over


def _in_round_two(spot: Spot) -> bool:
    """Whether Leduc's public card is on the table. OpenSpiel's two versions agree on that text."""
    return "[Public: " in spot.known[0] and "[Public: ]" not in spot.known[0]
