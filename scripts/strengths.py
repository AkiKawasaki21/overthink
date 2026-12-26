"""For which bots do a few steps of simple thinking help and many hurt?

Pattern (c) was seen and tested for one strength: a weak bot, which loses 25% of what random play
loses. This looks at stronger and weaker bots in the same results. Nobody predicted anything here,
so it is a description and not a test.

Usage: ./run python scripts/strengths.py    (about a minute, after scripts/new_decks.py)
Reads results/runs and results/new_decks/runs. Writes results/strengths.json and .md.
"""

import json
from collections.abc import Mapping, Sequence

from overthink.intervals import Interval
from overthink.last_call import FEW
from overthink.measures import Curves, Read, bot_at, ratio
from overthink.patterns import MANY_STEPS, MORE_HURTS_KIND, MORE_HURTS_TIMING
from overthink.tables import game_words, measure, save, show, table
from scripts.figures import games, load

SHARES = (0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0.01)
STEPS = (FEW, MANY_STEPS)
Found = dict[str, dict[float, dict[int, Interval | None]]]  # by deck, strength and steps


def ratio_at(share: float, steps: int) -> Read:
    """Loss with thinking divided by loss without it, for a bot of one strength."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        return ratio(bot, steps) if bot else None

    return read


def training_at(share: float) -> Read:
    """How many passes of training a bot of this strength has had."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, share)
        return bot.training if bot else None

    return read


def look(decks: Sequence[str]) -> tuple[Found, dict[float, list[float]]]:
    groups = {deck: load(deck, MORE_HURTS_KIND, MORE_HURTS_TIMING) for deck in decks}
    ratios: Found = {
        deck: {
            share: {steps: measure(group, ratio_at(share, steps)) for steps in STEPS}
            for share in SHARES
        }
        for deck, group in groups.items()
    }
    training = {
        share: [
            passes
            for group in groups.values()
            if (passes := training_at(share)(group.typical)) is not None
        ]
        for share in SHARES
    }
    return ratios, training


def helps(cell: Interval | None) -> bool:
    return cell is not None and cell.centre < 1


def hurts(cell: Interval | None) -> bool:
    return cell is not None and cell.centre > 1


def counts(ratios: Found) -> dict[float, dict[str, int]]:
    """In how many decks a few steps help, many hurt, and both, for each strength."""
    found = {}
    for share in SHARES:
        rows = [row[share] for row in ratios.values()]
        found[share] = {
            "few_help": sum(helps(row[FEW]) for row in rows),
            "many_hurt": sum(hurts(row[MANY_STEPS]) for row in rows),
            "both": sum(helps(row[FEW]) and hurts(row[MANY_STEPS]) for row in rows),
        }
    return found


def report(ratios: Found, training: Mapping[float, Sequence[float]]) -> list[str]:
    found, decks = counts(ratios), len(ratios)
    summary = [
        [
            f"{share:.0%}",
            f"{min(training[share]):.1f} to {max(training[share]):.1f}",
            *(f"{found[share][name]} of {decks}" for name in ("few_help", "many_hurt", "both")),
        ]
        for share in SHARES
    ]
    rows = [
        [game_words(deck), *(show(row[share][steps]) for share in SHARES)]
        for steps in STEPS
        for deck, row in ratios.items()
    ]
    head = ["Deck", *(f"{share:.0%}" for share in SHARES)]
    return [
        "# For which bots do a few steps help and many hurt?",
        "Made by `scripts/strengths.py`. Leduc, simple thinking before every move, full training "
        "passes, 20 random starts, 95% intervals in brackets. A bot's strength is what it loses, "
        "as a share of what random play loses. A weak bot is at 25%. I looked at this last, so it "
        "describes and does not test. Help and hurt go by the middle values.",
        table(
            [
                "Strength",
                "Passes of training",
                f"{FEW} steps help in",
                f"{MANY_STEPS:,} steps hurt in",
                "Both in",
            ],
            summary,
        ),
        f"So the turn belongs to weak bots only. Much weaker bots gain with {FEW} and with "
        f"{MANY_STEPS:,} steps. Much stronger bots lose with both.",
        f"## Loss with {FEW} steps, divided by the loss without thinking",
        table(head, rows[:decks]),
        f"## Loss with {MANY_STEPS:,} steps, divided by the loss without thinking",
        table(head, rows[decks:]),
    ]


def content_of(ratios: Found, training: Mapping[float, Sequence[float]]) -> dict:
    return {
        "counts": {str(share): count for share, count in counts(ratios).items()},
        "training": {str(share): list(passes) for share, passes in training.items()},
        "ratios": {
            deck: {
                str(share): {str(steps): cell and cell._asdict() for steps, cell in cells.items()}
                for share, cells in row.items()
            }
            for deck, row in ratios.items()
        },
    }


def main(decks: Sequence[str] | None = None) -> int:
    chosen = decks or sorted(
        (game for game in games() if game.startswith("leduc")),
        key=lambda game: int(game.removeprefix("leduc-")),
    )
    parts = look(chosen)
    print(save("strengths", json.loads(json.dumps(content_of(*parts))), report(*parts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
