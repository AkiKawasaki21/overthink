"""One real hand that shows why long thinking can hurt, before and after thinking.

It is chosen by a rule, not by eye. The deck is the one where many steps hurt weak bots the most.
The training level is where bots have just become weak bots or better. Of the 20 bots there, take
the one whose harm is closest to the average. Then take the decision where the new answer costs it
the most: where putting back the trained answer saves the most.

Usage: ./run python scripts/one_hand.py    (about half a minute on one core)
Writes results/one_hand.json and results/one_hand.md, for the paper and the demo page.
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink.betting import last_own_node, walk_down
from overthink.last_call import FEW, KEPT, LAST_CALL
from overthink.leduc import ANTE, RAISE_SIZES, RAISES_AT_END, Leduc, Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import WEAK_SHARE
from overthink.patterns import MANY_STEPS
from overthink.solver import PLAYERS
from overthink.sweep import first_regrets, open_game
from overthink.tables import RESULTS, number, save, table
from overthink.thinking import _solve, stack_plans, starting_reach
from overthink.values import round_two_start_reach, round_two_values

ROOT = Path(__file__).resolve().parent.parent
CARDS = ("9", "10", "J", "Q", "K", "A")
SEEDS = range(1, 21)  # the random starts of the plan
STEPS = (FEW, MANY_STEPS)
OPPONENT, BOT = 0, 1  # the bot sits second
ANSWERS, LAST = (
    3,
    5,
)  # places in round two: the opponent answers the bot's raise; the bot's last word
FOLD, CALL, RAISE_AGAIN = 0, 1, 2
CHANGED = 0.1  # a decision counts as changed if a move becomes this much more or less likely
ROUND_ONE = {  # how round one ended, see ROUND_TREE
    0: "both checked",
    1: "the opponent raised and the bot called",
    2: "the opponent checked, the bot raised, the opponent called",
    3: "the opponent raised, the bot raised again, the opponent called",
    4: "the opponent checked, the bot raised, the opponent raised again, the bot called",
}


class Spot(NamedTuple):
    """One decision of the bot in round two."""

    place: int
    ending: int  # of round one
    table: int
    hand: int


class Player(NamedTuple):
    """One of the 20 bots, before and after thinking."""

    seed: int
    trained: Strategy
    loss: float
    thinking: dict[int, Strategy]
    losses: dict[int, float]

    @property
    def harm(self) -> float:
        return self.losses[MANY_STEPS] / self.loss


def worst_deck() -> int:
    """The deck where many steps hurt weak bots the most."""
    ratios = json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    known = {game: row["nowhere"][str(MANY_STEPS)]["centre"] for game, row in ratios.items()}
    return int(max(known, key=known.__getitem__).removeprefix("leduc-"))


def first_weak_level(ranks: int, levels: Sequence[int]) -> int:
    """The first training level where the typical bot is a weak bot or better."""
    game = open_game("leduc", ranks)
    losses = [[game.loss(b) for b in game.train(levels, first_regrets(game, s))] for s in SEEDS]
    typical = np.exp(np.log(losses).mean(axis=0))
    weak = np.flatnonzero(typical <= WEAK_SHARE * game.loss(game.random_play()))
    if not len(weak):
        raise ValueError(f"no weak bot with {ranks} ranks after {levels[-1]} passes")
    return levels[int(weak[0])]


def meet(ranks: int, passes: int, seed: int) -> Player:
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    flat = game.train([passes], first_regrets(game, seed))[0]
    thoughts = game.think(flat, "simple", "every_move", list(STEPS))
    plans = {s: from_fast(leduc, plan) for s, plan in zip(STEPS, thoughts.strategies, strict=True)}
    losses = {s: float(loss) for s, loss in zip(STEPS, thoughts.losses, strict=True)}
    return Player(seed, from_fast(leduc, flat), float(game.loss(flat)), plans, losses)


def with_answer(bot: Strategy, other: Strategy, spot: Spot) -> Strategy:
    """`bot`, but with the other bot's answer in one spot."""
    place, *where = spot
    node = bot.round2[place].copy()
    node[(slice(None), *where)] = other.round2[place][(slice(None), *where)]
    return bot._replace(round2=tuple(node if i == place else x for i, x in enumerate(bot.round2)))


def most_harmful(player: Player, ranks: int) -> tuple[Spot, float]:
    """Where putting back the trained answer saves the most, and how much."""
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    old, new = player.trained, player.thinking[MANY_STEPS]
    best, most = None, 0.0
    for place in range(len(old.round2)):
        change = np.abs(old.round2[place] - new.round2[place]).max(axis=0)
        for ending, table_card, hand in np.argwhere(change > CHANGED):
            spot = Spot(place, int(ending), int(table_card), int(hand))
            loss = game.loss(to_fast(leduc, with_answer(new, old, spot)))
            if player.losses[MANY_STEPS] - loss > most:
                best, most = spot, float(player.losses[MANY_STEPS] - loss)
    if best is None:
        raise ValueError("no single answer does any harm")
    return best, most


def belief(leduc: Leduc, spot: Spot, reach: np.ndarray) -> np.ndarray:
    """How likely the bot thinks each card of the opponent is, given how it would have played."""
    weights = leduc.deal_with_public[spot.table][spot.hand] * reach
    return weights / weights.sum()


def nested_reach(leduc: Leduc, bot: Strategy, steps: int) -> np.ndarray:
    """How the opponent in the bot's head reaches the bot's last decision, for every card."""
    start, trained = starting_reach(leduc, [bot]), stack_plans([bot])
    known, guess, root = start, trained, 0
    path = [LAST]
    while (above := last_own_node(path[0])) is not None:
        path.insert(0, above)
    for place in path:
        known = tuple(walk_down(p, guess, known[p], root).nodes[place] for p in PLAYERS)
        guess, root = _solve(leduc, known, [steps], place)[steps], place
    return known[OPPONENT][0]


def trained_reach(leduc: Leduc, bot: Strategy) -> np.ndarray:
    first = walk_down(OPPONENT, bot.round1, np.ones(leduc.ranks))
    return walk_down(OPPONENT, bot.round2, round_two_start_reach(leduc, first)).nodes[LAST]


def stakes(spot: Spot) -> tuple[int, int]:
    """What folding costs, and what calling can win or lose."""
    before = int(ANTE + RAISE_SIZES[0] * RAISES_AT_END[spot.ending])
    return before + RAISE_SIZES[1], before + 2 * RAISE_SIZES[1]


def value_of_calling(leduc: Leduc, spot: Spot, believed: np.ndarray) -> float:
    strength = np.arange(leduc.ranks)
    strength[spot.table] = leduc.ranks  # a pair beats everything
    return float((believed * np.sign(strength[spot.hand] - strength)).sum() * stakes(spot)[1])


def raises_again_with(leduc: Leduc, bot: Strategy, spot: Spot) -> list[bool]:
    """With which cards a perfect opponent raises again here, against this bot."""
    answers: dict[int, np.ndarray] = {}

    def remember_best(place: int, values: np.ndarray) -> np.ndarray:
        answers[place] = values.argmax(axis=0)
        return values.max(axis=0)

    first = walk_down(BOT, bot.round1, np.ones(leduc.ranks))
    second = walk_down(BOT, bot.round2, round_two_start_reach(leduc, first))
    round_two_values(leduc, OPPONENT, bot.round2, second, remember_best)
    return [bool(x) for x in answers[ANSWERS][spot.ending, spot.table] == RAISE_AGAIN]


def look(leduc: Leduc, player: Player, spot: Spot, steps: int | None) -> dict:
    """The bot in this spot: what it believes, what it does, and how it is punished."""
    bot = player.thinking[steps] if steps else player.trained
    reach = nested_reach(leduc, player.trained, steps) if steps else trained_reach(leduc, bot)
    believed = belief(leduc, spot, reach[spot.ending, spot.table])
    return {
        "loss": player.losses[steps] if steps else player.loss,
        "calls": float(bot.round2[LAST][CALL, spot.ending, spot.table, spot.hand]),
        "believes": [float(x) for x in believed],
        "calling_is_worth": value_of_calling(leduc, spot, believed),
        "perfect_opponent_raises_with": raises_again_with(leduc, bot, spot),
    }


def changed_its_mind(player: Player, spot: Spot) -> bool:
    """Whether the bot called at a last fold or call, also after a few steps, and now folds."""
    if spot.place not in KEPT[LAST_CALL]:
        return False
    place, *where = spot
    bots = (player.trained, player.thinking[FEW], player.thinking[MANY_STEPS])
    trained, few, many = (bot.round2[place][(slice(None), *where)] for bot in bots)
    return bool(trained[CALL] > 0.5 and few[CALL] > 0.5 and many[FOLD] > 0.5)


def find() -> dict:
    """The hand, and everything the page and the paper say about it."""
    ranks = worst_deck()
    if ranks != len(CARDS):
        raise ValueError(f"the cards have names for {len(CARDS)} ranks, not {ranks}")
    levels = json.loads((ROOT / "plan.json").read_text())["training"]["full"]["levels"][:8]
    passes = first_weak_level(ranks, levels)
    players = [meet(ranks, passes, seed) for seed in SEEDS]
    typical = float(np.exp(np.mean([np.log(player.harm) for player in players])))
    spots = {player.seed: most_harmful(player, ranks) for player in players}
    chosen = min(players, key=lambda player: abs(np.log(player.harm / typical)))
    spot, saved = spots[chosen.seed]
    if spot.place != LAST:
        raise ValueError("the hand is not the bot's last fold or call: write other words")
    leduc, (fold, call) = make_leduc(ranks), stakes(spot)
    return {
        "ranks": ranks,
        "cards": CARDS,
        "passes": passes,
        "seed": chosen.seed,
        "harm": chosen.harm,
        "typical_harm": typical,
        "spot": spot._asdict(),
        "round_one": ROUND_ONE[spot.ending],
        "fold_costs": fold,
        "call_wins_or_loses": call,
        "views": {str(steps or 0): look(leduc, chosen, spot, steps) for steps in (None, *STEPS)},
        "saved_by_the_trained_answer": saved,
        "bots": len(players),
        "bots_whose_worst_answer_is_a_last_fold_or_call": sum(
            found.place in KEPT[LAST_CALL] for found, _ in spots.values()
        ),
        "bots_that_fold_there_and_called_before": sum(
            changed_its_mind(player, spots[player.seed][0]) for player in players
        ),
    }


def percent(share: float) -> str:
    return f"{100 * share:.0f}%"


def raising_cards(view: Mapping) -> str:
    cards = [c for c, does in zip(CARDS, view["perfect_opponent_raises_with"], strict=True) if does]
    return "every card" if len(cards) == len(CARDS) else " and ".join(cards) or "no card"


def views_table(found: Mapping) -> str:
    names = {"0": "No thinking", str(FEW): f"{FEW} steps", str(MANY_STEPS): f"{MANY_STEPS:,} steps"}
    views = [found["views"][key] for key in names]
    rows = [
        ["The bot calls", *(percent(view["calls"]) for view in views)],
        *(
            [f"It thinks: the opponent has {card}", *(percent(v["believes"][i]) for v in views)]
            for i, card in enumerate(CARDS)
        ),
        ["So calling is worth, in chips", *(f"{view['calling_is_worth']:.2f}" for view in views)],
        ["Folding is worth", *(f"-{found['fold_costs']}" for _ in views)],
        ["A perfect opponent raises here with", *(raising_cards(view) for view in views)],
        ["Loss per hand of the whole bot", *(number(view["loss"]) for view in views)],
    ]
    return table(["", *names.values()], rows)


def report(found: Mapping) -> list[str]:
    spot = found["spot"]
    hand, table_card = CARDS[spot["hand"]], CARDS[spot["table"]]
    return [
        "# One real hand",
        f"Made by `scripts/one_hand.py`. Leduc with {found['ranks']} ranks: two each of "
        f"{', '.join(CARDS)}. The bot had {found['passes']} passes of training and thinks before "
        "every move, with the simple kind. Of the 20 bots, this is the one whose harm from "
        f"{MANY_STEPS:,} steps is closest to the average: {number(found['harm'])} times the loss "
        f"(average {number(found['typical_harm'])}). The hand is the one where the new answer "
        "costs it the most.",
        f"**The hand.** The bot holds {hand}. In round one {found['round_one']}. The table card is "
        f"{table_card}. Now the opponent checks, the bot raises, and the opponent raises again. "
        f"Folding costs {found['fold_costs']} chips. Calling wins or loses "
        f"{found['call_wins_or_loses']}.",
        views_table(found),
        f"With its trained answer in this one spot, the bot that thinks for {MANY_STEPS:,} steps "
        f"would lose {number(found['saved_by_the_trained_answer'])} less per hand.",
        f"**It is not a rare case.** In "
        f"{found['bots_whose_worst_answer_is_a_last_fold_or_call']} of the {found['bots']} bots "
        "the most harmful answer is a last fold or call. In "
        f"{found['bots_that_fold_there_and_called_before']} of them the bot now folds a hand that "
        f"it called before thinking and after {FEW} steps.",
    ]


def main() -> int:
    found = find()
    print(save("one_hand", found, report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
