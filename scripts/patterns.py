"""Two patterns that nobody predicted. Do they hold in the results we already have?

A second reviewer saw them in the poker results after the locked games had opened:
(b) resolving stops helping after about 0.8 passes of training for each step of thinking;
(c) with simple thinking before every move, a weak bot does best with 8 to 32 steps, and with
    1,024 steps it is worse off than without thinking.
This only looks back. The real test is on five new decks: see GUESSES.md and new_decks.py.

Usage: ./run python scripts/patterns.py
Reads results/runs. Writes results/patterns.json and results/patterns.md.
"""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from overthink import patterns
from overthink.intervals import Interval
from overthink.measures import worth_at
from overthink.patterns import (
    FEW_STEPS,
    MANY_STEPS,
    MORE_HURTS_KIND,
    MORE_HURTS_TIMING,
    RATE,
    RATE_KIND,
    RATE_STEPS,
    RATE_WITHIN,
    Rate,
    rate_of,
)
from overthink.runs import RUNS, Run
from overthink.tables import (
    WAYS,
    WEAK_SHARE,
    Group,
    every_game,
    game_words,
    load_group,
    measure,
    number,
    save,
    show,
    table,
)

ROOT = Path(__file__).resolve().parent.parent
SHOWN_STEPS = (1, 4, 8, 16, 32, 64, 256, 1024)

Load = Callable[[str, str, str], Group]  # game, kind and timing
Rates = dict[int, Rate]  # by the number of steps


def rates(load: Load, game: str, timing: str) -> Rates:
    """Passes of training for each step of thinking, where resolving stops helping."""
    group = load(game, RATE_KIND, timing)
    return {steps: rate_of(group, steps) for steps in RATE_STEPS}


def rate_cell(rate: Rate) -> str:
    words = "none" if rate.middle is None else number(rate.middle)
    return words if rate.near else f"**{words}**"


def usual_rate(found: Sequence[Rate]) -> float:
    """The middle of several rates, on a log scale."""
    logs = [math.log(rate.middle) for rate in found if rate.middle is not None]
    return math.exp(sum(logs) / len(logs))


def rates_table(found: Mapping[tuple[str, str], Rates]) -> str:
    rows = [
        [game_words(game), WAYS[timing], *(rate_cell(row[steps]) for steps in RATE_STEPS)]
        for (game, timing), row in found.items()
    ]
    return table(["Game", "Thinking", *(f"{steps:,} steps" for steps in RATE_STEPS)], rows)


def worth_by_steps(load: Load, game: str) -> dict[int, Interval | None]:
    group = load(game, MORE_HURTS_KIND, MORE_HURTS_TIMING)
    return {steps: measure(group, worth_at(WEAK_SHARE, steps)) for steps in SHOWN_STEPS}


def worth_table(load: Load, games: Sequence[str]) -> str:
    rows = []
    for game in games:
        typical = load(game, MORE_HURTS_KIND, MORE_HURTS_TIMING).typical
        cells = [show(found) for found in worth_by_steps(load, game).values()]
        holds = "yes" if patterns.more_steps_hurt(typical) else "**no**"
        rows.append([game_words(game), *cells, f"{patterns.best_steps(typical):,}", holds])
    head = ["Game", *(f"{steps:,}" for steps in SHOWN_STEPS), "Best number of steps", "(c) holds"]
    return table(head, rows)


def counted(found: Mapping[tuple[str, str], Rates]) -> tuple[int, int, int]:
    """How many rates there are, how many are near 0.8, and how many with the whole interval."""
    cells = [cell for row in found.values() for cell in row.values()]
    return len(cells), sum(cell.near for cell in cells), sum(cell.wholly_near for cell in cells)


def poker_words(found: Mapping[tuple[str, str], Rates]) -> str:
    asked, near, wholly = counted(found)
    rate = number(usual_rate([cell for row in found.values() for cell in row.values()]))
    return (
        f"In the nine poker decks {near} of {asked} rates are within a factor of {RATE_WITHIN} of "
        f"{RATE} ({number(RATE / RATE_WITHIN)} to {number(RATE * RATE_WITHIN)}), and {wholly} with "
        f"their whole 95% interval. The usual rate is {rate}. Bold marks a rate outside."
    )


def report(load: Load, plan: Mapping) -> tuple[dict, list[str]]:
    games = every_game(plan)
    poker = [game for game in games if game.startswith("leduc")]
    others = [game for game in games if game not in poker]
    all_rates = {(game, way): rates(load, game, way) for game in games for way in WAYS}
    in_poker = {key: row for key, row in all_rates.items() if key[0] in poker}
    elsewhere = {key: row for key, row in all_rates.items() if key[0] in others}
    asked, near, _ = counted(elsewhere)
    typical = {game: load(game, MORE_HURTS_KIND, MORE_HURTS_TIMING).typical for game in games}
    holds = {game: patterns.more_steps_hurt(typical[game]) for game in games}
    few = f"{FEW_STEPS[0]} to {FEW_STEPS[-1]}"
    parts = [
        "# Two patterns that nobody predicted",
        "Made by `scripts/patterns.py`. The author's second Claude saw both in the poker results "
        "after the locked games had opened, so these tables only look back. The real test is on "
        "five new decks. Full training passes, 20 random starts, 95% intervals in brackets.",
        "## (b) Safe thinking needs about as many steps as the bot had training",
        "Passes of training after which resolving stops helping, divided by the number of steps.",
        rates_table(in_poker),
        poker_words(in_poker),
        "**Only in poker.** In Liar's Dice and Goofspiel "
        f"{near} of {asked} rates are that close to {RATE}.",
        rates_table(elsewhere),
        "## (c) Simple thinking before every move: a few steps help weak bots, many hurt them",
        "What thinking is worth to a weak bot, as a multiple of its training, by the number of "
        "steps. Below 1 the bot loses more than without thinking. (c) holds if the best number of "
        f"steps is {few} and {MANY_STEPS:,} steps are worth less than 1.",
        worth_table(load, poker),
        f"(c) holds in {sum(holds[game] for game in poker)} of {len(poker)} poker decks. In the "
        f"other games it holds in {sum(holds[game] for game in others)} of {len(others)}.",
        worth_table(load, others),
    ]
    content = {
        "passes_per_step": {
            f"{game} {way}": {
                str(steps): {
                    "middle": rate.middle,
                    "interval": rate.interval and rate.interval._asdict(),
                }
                for steps, rate in row.items()
            }
            for (game, way), row in all_rates.items()
        },
        "worth_every_move": {
            game: {
                str(s): cell and cell._asdict() for s, cell in worth_by_steps(load, game).items()
            }
            for game in games
        },
        "best_steps": {game: patterns.best_steps(typical[game]) for game in games},
        "more_steps_hurt": holds,
    }
    return content, parts


def main() -> int:
    plan = json.loads((ROOT / "plan.json").read_text())

    def load(game: str, kind: str, timing: str) -> Group:
        return load_group(ROOT / RUNS, Run(game, "full", kind), timing)

    print(save("patterns", *report(load, plan)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
