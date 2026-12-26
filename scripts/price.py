"""Over how many hands does thinking pay, if a weak bot thinks as long as in the worth tables?

results/thinking_kinds.md has two numbers for a weak bot: how much training 1,024 steps are worth,
and over how many hands thinking is the cheaper choice. The plan measures the second number where it
is best, and that is with far fewer steps. A strict reviewer of the paper found that readers take
both for the same number of steps. So this puts the two prices side by side. It repeats no test. It
also shows the price for strong bots and on the demo page, and how little training makes a weak bot.

Usage: ./run python scripts/price.py    (some seconds, after new_decks.py and two_sliders.py)
Reads results/runs and results/new_decks/runs. Writes results/price.json and results/price.md.
"""

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import NamedTuple

from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.measures import (
    STRONG_SHARE,
    WEAK_SHARE,
    Bot,
    Curves,
    Read,
    best_break_even_hands,
    bot_at,
    worth,
)
from overthink.patterns import MANY_STEPS
from overthink.tables import (
    KINDS,
    RESULTS,
    WAYS,
    Group,
    every_game,
    game_words,
    measure,
    number,
    save,
    show,
    table,
)
from scripts.figures import games, load
from scripts.speeds import in_order

ROOT = Path(__file__).resolve().parent.parent
NAME = "price"
UPDATE = "one_step"  # the kind that does not solve anything
NOTHING = "none"  # thinking makes the bot worse, so it is never worth its price
NOT_RUN = "not run"  # the new decks were run with two kinds only
IN_NEW_DECKS = ("simple", "resolving")  # and on the demo page


class Price(NamedTuple):
    """One game, kind of thinking and timing, for a weak bot."""

    long: float  # hands over which MANY_STEPS are the cheaper choice. 0 if they make it worse
    long_interval: Interval | None  # None if some starts give 0
    best: float  # the same with the best number of steps
    best_steps: int | None  # that number, or None if thinking is never worth its price


Prices = Mapping[str, Mapping[str, Mapping[str, Price]]]  # [kind][timing][game]


class Found(NamedTuple):
    """Everything that the report shows."""

    prices: Prices  # for weak bots
    training: Mapping[str, float]  # passes of training that make a weak bot, in every game
    strong: Mapping[str, Mapping[str, Mapping[str, Interval | None]]]  # hands with MANY_STEPS
    on_the_page: float  # the most hands with MANY_STEPS at any training that the demo page offers


def hands_with(steps: int, share: float = WEAK_SHARE) -> Read:
    """Hands over which so many steps are cheaper than the training that gives the same loss, for a
    bot that loses this share of what random play loses."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        times = worth(curves, bot, steps) if bot else None
        if bot is None or times is None:
            return None
        extra = (times - 1) * bot.training * curves.positions_per_level
        return max(extra, 0.0) / bot.cost[steps]

    return read


def training_of_weak_bots() -> dict[str, float]:
    """Passes of training that a weak bot has had, in every game, the new decks too."""
    found = {}
    for game in games():
        bot = bot_at(load(game, "simple", "once").typical, WEAK_SHARE)
        if bot is None:
            raise ValueError(f"{game} has no weak bot")
        found[game] = bot.training
    return found


def strong_price(game: str, kind: str, timing: str) -> Interval | None:
    """Hands over which MANY_STEPS pay for a strong bot. None if they make it worse, or if some
    start has no such bot."""
    group, read = load(game, kind, timing), hands_with(MANY_STEPS, STRONG_SHARE)
    hands = read(group.typical)
    return measure(group, read) if hands else None


def most_on_the_page() -> float:
    """The demo page: the most hands over which MANY_STEPS pay, for any training that it offers."""
    game = f"leduc-{json.loads((RESULTS / 'two_sliders.json').read_text())['ranks']}"
    found = []
    for kind in IN_NEW_DECKS:
        curves = load(game, kind, "every_move").typical
        place = curves.budgets.index(MANY_STEPS)
        for level, trained, losses, costs in zip(
            curves.levels, curves.trained, curves.thinking, curves.positions_per_hand, strict=True
        ):
            loss, cost = losses[place], costs[place]
            if loss is None or cost is None:
                raise ValueError(f"{MANY_STEPS} steps were not run after {level} passes")
            bot = Bot(level, trained, {MANY_STEPS: loss}, {MANY_STEPS: cost})
            times = worth(curves, bot, MANY_STEPS)
            if times is None:
                raise ValueError(f"the worth after {level} passes was not measured")
            found.append(max(times - 1, 0) * level * curves.positions_per_level / cost)
    return max(found)


def price_of(group: Group) -> Price:
    read, bot = hands_with(MANY_STEPS), bot_at(group.typical, WEAK_SHARE)
    long = read(group.typical)
    if bot is None or long is None:
        raise ValueError("no price for a weak bot")
    best, steps = best_break_even_hands(group.typical, bot)
    return Price(long, measure(group, read), best, steps)


def games_with(plan: Mapping, kind: str) -> list[str]:
    """The games of the plan, and the new decks if this kind was run there."""
    new = NEW_DECKS if kind in IN_NEW_DECKS else ()
    return [*every_game(plan), *(f"leduc-{ranks}" for ranks in new)]


def timings_of(plan: Mapping, kind: str) -> list[str]:
    return [timing for timing in WAYS if timing in plan["thinking"][kind]]


def collect(plan: Mapping) -> Found:
    return Found(
        prices={
            kind: {
                timing: {
                    game: price_of(load(game, kind, timing)) for game in games_with(plan, kind)
                }
                for timing in timings_of(plan, kind)
            }
            for kind in KINDS
        },
        training=training_of_weak_bots(),
        strong={
            kind: {
                timing: {game: strong_price(game, kind, timing) for game in games_with(plan, kind)}
                for timing in timings_of(plan, kind)
            }
            for kind in KINDS
            if kind != UPDATE
        },
        on_the_page=most_on_the_page(),
    )


def solving(prices: Prices) -> list[Price]:
    """All prices of the kinds that solve something."""
    return [
        price
        for kind, by_timing in prices.items()
        if kind != UPDATE
        for by_game in by_timing.values()
        for price in by_game.values()
    ]


def dearest(found: Found) -> tuple[Interval, str]:
    """The most hands for a strong bot, and in words where that is."""
    cells = [
        (hands, f"{KINDS[kind]}, {WAYS[timing]}, {game_words(game)}")
        for kind, by_timing in found.strong.items()
        for timing, by_game in by_timing.items()
        for game, hands in by_game.items()
        if hands
    ]
    return max(cells, key=lambda one: one[0].centre)


def cell(price: Price) -> str:
    if price.best_steps is None:
        return NOTHING
    return f"{number(price.best)} ({price.best_steps})"


def training_words(training: Mapping[str, float]) -> str:
    """How little training makes a weak bot."""
    families = {"Leduc": "leduc", "Liar's Dice": "liars_dice", "Goofspiel": "goofspiel"}
    spans = {
        words: sorted(passes for game, passes in training.items() if game.startswith(name))
        for words, name in families.items()
    }
    parts = [f"{some[0]:.0f} to {some[-1]:.0f} in {words}" for words, some in spans.items() if some]
    return (
        f"A weak bot, which loses {WEAK_SHARE:.0%} of what random play loses, has had very little "
        f"training: {min(training.values()):.0f} to {max(training.values()):.0f} passes in all "
        f"{len(training)} games ({', '.join(parts)})."
    )


def report(found: Found) -> list[str]:
    prices = found.prices
    dear = max(price.long for price in solving(prices))
    if dear >= 1:
        raise ValueError("long solves pay for a hand or more: write other words")
    most, where = dearest(found)
    ways = [(kind, timing) for kind, by_timing in prices.items() for timing in by_timing]
    names = in_order(list(prices["simple"]["once"]))

    def shown(show_price: Callable[[Price], str], price: Price | None) -> str:
        return show_price(price) if price else NOT_RUN

    def rows(show_price: Callable[[Price], str]) -> list[list[str]]:
        return [
            [
                game_words(game),
                *(shown(show_price, prices[kind][timing].get(game)) for kind, timing in ways),
            ]
            for game in names
        ]

    heads = ["Game", *(f"{KINDS[kind].capitalize()}, {WAYS[timing]}" for kind, timing in ways)]
    return [
        "# What does long thinking cost?",
        f"Made by `scripts/{NAME}.py`. Thinking costs something in every hand, and training only "
        "once. So for each number of steps there is a number of hands over which thinking is the "
        "cheaper way to the same loss. After that, more training would have been cheaper. "
        "Full training passes, 20 random starts, 95% intervals in brackets. The tables are for "
        "weak bots. The new decks were run with two kinds of thinking only.",
        f"**For a weak bot, {MANY_STEPS:,} steps do not pay for even one hand,** with any kind of "
        f"thinking that solves something. The most is {number(dear)} hands. So the worth of "
        f"{MANY_STEPS:,} steps in the other tables says how good long thinking is, and not that it "
        "is cheap. Thinking pays for longer with fewer steps.",
        f"For a strong bot, which loses {STRONG_SHARE:.1%} of what random play loses, "
        f"{MANY_STEPS:,} steps can pay for some hands: at most {show(most)} ({where}).",
        f"On the demo page {MANY_STEPS:,} steps pay for {number(found.on_the_page)} hands at most, "
        "for any training that the page offers.",
        training_words(found.training),
        f"## Hands with {MANY_STEPS:,} steps",
        "0 means that thinking makes the bot worse. The steps of the one-step update are playouts "
        "for each legal move.",
        table(heads, rows(lambda price: show(price.long_interval or price.long))),
        "## Hands with the best number of steps",
        "The number of steps is in brackets. For the games of the plan these are the hands of "
        "[thinking_kinds.md](thinking_kinds.md), which has their intervals.",
        table(heads, rows(cell)),
    ]


def content_of(found: Found) -> dict:
    prices = {
        kind: {
            timing: {
                game: {
                    **price._asdict(),
                    "long_interval": price.long_interval and price.long_interval._asdict(),
                }
                for game, price in by_game.items()
            }
            for timing, by_game in by_timing.items()
        }
        for kind, by_timing in found.prices.items()
    }
    strong = {
        kind: {
            timing: {game: hands and hands._asdict() for game, hands in by_game.items()}
            for timing, by_game in by_timing.items()
        }
        for kind, by_timing in found.strong.items()
    }
    return {
        "prices": prices,
        "training_of_weak_bots": dict(found.training),
        "strong": strong,
        "on_the_page": found.on_the_page,
    }


def main() -> int:
    found = collect(json.loads((ROOT / "plan.json").read_text()))
    print(save(NAME, content_of(found), report(found)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
